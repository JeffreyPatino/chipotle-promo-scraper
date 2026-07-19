import cv2
import os
import re
import requests
from dotenv import load_dotenv

load_dotenv()

def extract_text_from_frame_cloudflare(frame):
    """
    Calls Cloudflare Workers AI REST API to extract text from a single frame.
    """
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    
    if not account_id or not api_token:
        print("[-] CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN not set in .env. Skipping OCR.")
        return ""

    try:
        # Encode frame to JPEG
        success, encoded_image = cv2.imencode('.jpg', frame)
        if not success:
            print("[-] Failed to encode frame to JPEG.")
            return ""
            
        # Cloudflare AI expects an array of unsigned 8-bit integers for the image
        image_bytes = encoded_image.tobytes()
        image_array = list(image_bytes)
        
        url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/meta/llama-3.2-11b-vision-instruct"
        
        headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
        
        data = {
            "prompt": "You are a contest scanner. Look at this image carefully. Is there a prominent promo code, hidden word, or text-to-win keyword meant to be texted for a prize? (It is usually 4 to 10 capital letters, and may or may not say 'Text ... to 888222'). If you see a potential code, return ONLY the code itself. If there is no promo code or text whatsoever, return the exact word 'NONE'.",
            "image": image_array
        }
        
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code != 200:
            print(f"[-] Cloudflare API Error ({response.status_code}): {response.text}")
            return ""
            
        result = response.json()
        if result.get("success"):
            return result["result"]["response"]
        else:
            print(f"[-] Cloudflare AI execution failed: {result.get('errors')}")
            return ""
            
    except Exception as e:
        print(f"[-] Cloudflare OCR request failed: {e}")
        return ""

def process_video_for_code(video_path: str):
    """
    Scans the video backwards (1 frame per second), runs Cloudflare AI OCR,
    and stops immediately when the promo code is found.
    Returns the found code, or None.
    """
    print(f"[*] Processing video backwards: {video_path}")
    if not os.path.exists(video_path):
        print(f"[-] Video not found at {video_path}")
        return None

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("[-] Could not open video.")
        return None

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    step = int(fps) if fps > 0 else 30
    
    # Start at the very last frame and step backwards
    current_frame_pos = total_frames - 1
    found_code = None
    
    while current_frame_pos >= 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame_pos)
        ret, frame = cap.read()
        
        if not ret:
            current_frame_pos -= step
            continue
            
        seconds_from_end = int((total_frames - current_frame_pos) / (fps if fps > 0 else 30))
        print(f"[*] Analyzing frame {current_frame_pos}/{total_frames} ({seconds_from_end}s from end)...")
        
        text = extract_text_from_frame_cloudflare(frame)
        
        if text.strip():
            print(f"[*] Cloudflare AI Output:\n{text.strip()}\n---")
            # If the AI says 'NONE', it didn't find a code. Otherwise, trust the AI!
            if "NONE" not in text.upper():
                found_code = text.strip()
                print(f"[+] Found potential code via AI reasoning: {found_code}")
                # Save the winning frame to disk so the notifier can attach it as an image
                cv2.imwrite("detected_frame.jpg", frame)
                break
                
        # Move backwards by 1 second
        current_frame_pos -= step

    cap.release()
    
    if found_code:
        return found_code
        
    print("[-] Reached the beginning of the video. No code found.")
    return None

if __name__ == "__main__":
    pass
