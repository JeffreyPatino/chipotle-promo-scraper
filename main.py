import time
import os
import json
import instaloader
from datetime import datetime
from video_processor import process_video_for_code
from notifier import send_notification, send_video_detected_alert

STATE_FILE = "state.json"
TARGET_ACCOUNT = "chipotle"
# Setting polling interval aggressively as requested for the drop window
POLL_INTERVAL = 15 

# The World Cup Final is July 19, 2026. 
# Match starts 3:00 PM EST. Second half hydration break expected ~4:27 PM.
# Start aggressive polling at 4:22:30 PM EST with a 5-minute buffer.
WINDOW_START = datetime(2026, 7, 19, 16, 22, 30)
WINDOW_END = datetime(2026, 7, 19, 17, 0, 0)

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"last_shortcode": None}

def save_state(shortcode):
    with open(STATE_FILE, "w") as f:
        json.dump({"last_shortcode": shortcode}, f)

def check_for_new_post(L: instaloader.Instaloader, profile: instaloader.Profile, window_start: datetime):
    state = load_state()
    last_shortcode = state.get("last_shortcode")
    
    print(f"[*] Checking @{TARGET_ACCOUNT} for new posts...")
    
    # We only care about the absolute latest post
    for post in profile.get_posts():
        latest_post = post
        break
    else:
        print("[-] No posts found.")
        return
        
    print(f"[*] Latest post shortcode: {latest_post.shortcode} (Last known: {last_shortcode})")
    
    if latest_post.shortcode != last_shortcode:
        print("[+] NEW POST DETECTED!")
        
        # Check if the post is actually from our target window!
        if latest_post.date_utc < window_start:
            print(f"[-] Post was published at {latest_post.date_utc}, which is before the World Cup window. Ignoring.")
        elif latest_post.is_video:
            print("[+] Post is a video from the window. Downloading...")
            
            # Instantly alert the user that a video was found before we even begin downloading!
            send_video_detected_alert(latest_post.shortcode)
            
            # Download the post to a specific target folder
            target_dir = latest_post.shortcode
            os.makedirs(target_dir, exist_ok=True)
            L.download_post(latest_post, target=target_dir)
            
            # Find the downloaded .mp4 file
            video_file = None
            for f in os.listdir(target_dir):
                if f.endswith(".mp4"):
                    video_file = os.path.join(target_dir, f)
                    break
            
            if video_file:
                # Run the processor
                code = process_video_for_code(video_file)
                if code:
                    send_notification(code)
            else:
                print("[-] Could not locate downloaded video file.")
        else:
            print("[-] New post is not a video. Ignoring.")
            
        # Update state so we don't process this post again
        save_state(latest_post.shortcode)

def main():
    print("[*] Initializing Chipotle Promo Scraper...")
    L = instaloader.Instaloader(
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        quiet=True
    )
    
    # We must authenticate to bypass this.
    ig_user = os.getenv("IG_USERNAME")
    ig_pass = os.getenv("IG_PASSWORD")
    
    if ig_user:
        try:
            L.load_session_from_file(ig_user)
            print(f"[*] Successfully loaded injected session for {ig_user}!")
        except FileNotFoundError:
            print(f"[*] No session file found. Attempting raw login for {ig_user}...")
            if ig_pass:
                try:
                    L.login(ig_user, ig_pass)
                    print("[+] Login successful!")
                except Exception as e:
                    print(f"[-] Login failed: {e}")
                    return
            else:
                print("[-] IG_PASSWORD not found and no session file exists.")
                return
    else:
        print("[-] IG_USERNAME not found in .env! Anonymous scraping will likely fail with a 400 Bad Request.")
    
    try:
        profile = instaloader.Profile.from_username(L.context, TARGET_ACCOUNT)
    except Exception as e:
        print(f"[-] Failed to fetch profile: {e}")
        return

    print("[*] Waiting for the World Cup Final 2nd Hydration Break window...")
    
    while True:
        now = datetime.now()
        
        if now < WINDOW_START:
            # Sleep until the window starts
            sleep_secs = (WINDOW_START - now).total_seconds()
            print(f"[*] It is currently {now}. Sleeping for {sleep_secs} seconds until window starts.")
            time.sleep(min(sleep_secs, 3600)) # Wake up at least every hour to check clock
            continue
            
        if now > WINDOW_END:
            print("[*] The monitoring window has passed. Exiting.")
            break
            
        # Active polling window
        try:
            check_for_new_post(L, profile, WINDOW_START)
        except Exception as e:
            print(f"[-] Error during polling: {e}")
            
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
