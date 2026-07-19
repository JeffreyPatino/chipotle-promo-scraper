import instaloader
import os
from dotenv import load_dotenv

load_dotenv()

L = instaloader.Instaloader()
cookie_string = os.getenv("IG_COOKIE_STRING")
ig_user = os.getenv("IG_USERNAME")

if not cookie_string or not ig_user:
    print("[-] Missing IG_COOKIE_STRING or IG_USERNAME in .env")
    exit(1)

print(f"[*] Parsing raw cookie string for {ig_user}...")
for cookie in cookie_string.split("; "):
    if "=" in cookie:
        key, val = cookie.split("=", 1)
        L.context._session.cookies.set(key, val, domain=".instagram.com")

L.context.username = ig_user
try:
    L.save_session_to_file()
    print(f"[+] Successfully generated full Instaloader session file for {ig_user}!")
except Exception as e:
    print(f"[-] Failed: {e}")
