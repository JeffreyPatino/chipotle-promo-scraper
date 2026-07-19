import os
import requests
import re
from dotenv import load_dotenv

load_dotenv()

def extract_best_effort_code(raw_text: str):
    """
    Attempts to extract the most likely promo code by finding uppercase words
    and ignoring common conversational/instructional stop words.
    """
    words = re.findall(r'\b[A-Z0-9]{3,10}\b', raw_text.upper())
    stopwords = {"THE", "CODE", "IS", "TEXT", "TO", "FOR", "FREE", "PROMO", "AND", "IT", "NONE", "HERE"}
    candidates = [w for w in words if w not in stopwords]
    
    if candidates:
        return candidates[0] # Return the first strong candidate
    return None

def send_video_detected_alert(shortcode: str):
    """
    Sends an instant alert the second a video is detected, before downloading or processing begins.
    """
    webhook_url = os.getenv("WEBHOOK_URL")
    if not webhook_url:
        return
        
    message = f"The scraper has found a new video (ID: {shortcode}) and is downloading it! If you don't get a code in the next few seconds, check Instagram manually!"
    
    headers = {}
    if "ntfy.sh" in webhook_url:
        headers["Priority"] = "5"
        headers["Title"] = "🚨 NEW VIDEO DETECTED! 🚨"
        # Use the native iOS Instagram URL scheme to bypass Safari and open the app directly!
        headers["Actions"] = "view, Open Instagram, instagram://user?username=chipotle"
        
    try:
        requests.post(webhook_url, data=message.encode('utf-8'), headers=headers)
        print("[+] Video detection early-alert sent!")
    except Exception as e:
        print(f"[-] Failed to send early-alert: {e}")

def send_notification(raw_ai_text: str):
    """
    Sends two notifications: the raw text as a safety net, and the exact code for easy copying.
    """
    webhook_url = os.getenv("WEBHOOK_URL")
    
    # --- 1. The Best-Effort Clean Notification (for copy/pasting) ---
    best_code = extract_best_effort_code(raw_ai_text)
    if best_code:
        clean_message = f"{best_code}"
        print(f"\n[*] Extracted best-effort code for easy copying: {best_code}")
        
        if webhook_url:
            headers = {}
            if "ntfy.sh" in webhook_url:
                headers["Priority"] = "5"
                # Note: Cannot use emojis in HTTP headers without complex encoding, so we use plain text
                headers["Actions"] = f"view, TEXT CHIPOTLE NOW, sms:888222&body={best_code}"
                
            try:
                requests.post(webhook_url, data=clean_message.encode(encoding='utf-8'), headers=headers)
                print("[+] Clean copy/paste notification sent (with SMS button)!")
            except Exception as e:
                print(f"[-] Failed to send clean notification: {e}")

    # --- 2. The RAW Safety Notification ---
    raw_message = f"🚨 AI DETECTED TEXT 🚨\n\n{raw_ai_text}"
    print("\n" + "="*50)
    print(raw_message)
    print("="*50 + "\n\a")
    
    if webhook_url:
        headers = {}
        if "ntfy.sh" in webhook_url:
            headers["Priority"] = "5"
            
        try:
            requests.post(webhook_url, data=raw_message.encode(encoding='utf-8'), headers=headers)
            print("[+] Raw safety notification sent!")
        except Exception as e:
            print(f"[-] Failed to send raw notification: {e}")
            
    # --- 3. The Image Attachment (Visual Proof) ---
    # We do this LAST because uploading an image takes the longest, 
    # and we don't want it to delay the text notifications above!
    image_path = "detected_frame.jpg"
    if webhook_url and "ntfy.sh" in webhook_url and os.path.exists(image_path):
        try:
            with open(image_path, "rb") as f:
                requests.post(
                    webhook_url,
                    data=f,
                    headers={
                        "Title": "Screenshot of Winning Frame",
                        "Priority": "5",
                        "Filename": "detected_frame.jpg"
                    }
                )
            print("[+] Screenshot attachment sent to phone!")
            os.remove(image_path)
        except Exception as e:
            print(f"[-] Failed to send screenshot attachment: {e}")

if __name__ == "__main__":
    # Test the dual-notification system
    send_notification("The code is BURRITO to 888222")
