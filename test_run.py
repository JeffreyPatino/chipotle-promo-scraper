import instaloader
import os
from video_processor import process_video_for_code

def test():
    print("[*] Running manual test mode on @chipotle...")
    L = instaloader.Instaloader(
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        quiet=False
    )
    
    try:
        profile = instaloader.Profile.from_username(L.context, "chipotle")
    except Exception as e:
        print(f"[-] Failed to load profile: {e}")
        return
    
    print("[*] Finding the latest video post...")
    latest_video = None
    for post in profile.get_posts():
        if post.is_video:
            latest_video = post
            break
            
    if not latest_video:
        print("[-] No videos found on the account.")
        return
        
    print(f"[+] Found video! Shortcode: {latest_video.shortcode}. Downloading...")
    target_dir = latest_video.shortcode
    os.makedirs(target_dir, exist_ok=True)
    
    try:
        # Instaloader will treat target as the exact folder name
        L.download_post(latest_video, target=target_dir)
    except Exception as e:
        print(f"[-] Failed to download video: {e}")
        return
    
    video_file = None
    for f in os.listdir(target_dir):
        if f.endswith(".mp4"):
            video_file = os.path.join(target_dir, f)
            break
            
    if video_file:
        print(f"\n[*] Extracting frames and testing OCR on {video_file}...")
        code = process_video_for_code(video_file)
        if code:
            print(f"\n[+] Mock Test Complete! Found code: {code}")
        else:
            print("\n[-] Mock Test Complete! No matching promo code found.")
            print("(This is expected since the current latest video is not the World Cup promo!)")
    else:
        print("[-] Failed to find the .mp4 file after download.")

if __name__ == "__main__":
    test()
