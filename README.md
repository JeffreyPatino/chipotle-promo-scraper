# Chipotle Promo Scraper (World Cup Edition)

A high-performance, locally-run Python scraper designed to instantly extract text-to-win promo codes from Instagram videos using **Cloudflare Workers AI** and **OpenCV**. 

Built specifically to give a massive speed advantage during Chipotle's 2026 World Cup Final "Hydration Break" promotion, where only the first 100,000 users to text a hidden code win a free burrito.

---

## Architecture

The system is designed to leverage local hardware to bypass social media bot-protection, while strictly offloading the heavy OCR/AI lifting to the cloud.

```mermaid
sequenceDiagram
    participant Mac as "Local Mac (main.py)"
    participant IG as "Instagram (@chipotle)"
    participant OpenCV as "OpenCV (cv2)"
    participant CF as "Cloudflare AI"
    participant Webhook as "NTFY (iOS)"

    Note over Mac,IG: 1. The Polling Phase
    loop Every 15s during match window
        Mac->>IG: Check metadata for new post
        IG-->>Mac: Post Metadata
    end
    
    Mac->>IG: Detects NEW Video
    IG-->>Mac: Downloads .mp4 file to laptop

    Note over Mac,CF: 2. The Processing Phase
    Mac->>OpenCV: Start scanning backwards from last frame
    loop 1 Frame per Second (Backwards)
        OpenCV->>CF: HTTP POST: Analyze this image frame
        Note right of CF: llama-3.2-11b-vision-instruct
        CF-->>OpenCV: Returns extracted text & reasoning
        OpenCV->>OpenCV: NLP filter to find code
        alt Code Found
            OpenCV->>Mac: Stop loop, return CODE
        else No Code
            OpenCV->>OpenCV: Step backward 1 second
        end
    end

    Note over Mac,Webhook: 3. The Notification Phase
    Mac->>Webhook: HTTP POST: Trigger webhook with CODE
    Webhook-->>Mac: Delivers instant Push Notification with 1-Tap SMS deep link
```

## Key Engineering Decisions

### 1. Local Execution to Bypass IP Bans
While it is tempting to deploy a scraper to a serverless environment like AWS Lambda or Cloudflare Workers, Instagram aggressively blocks IP addresses originating from known data centers. By running `instaloader` locally on a residential IP address and polling only during a strict 2-hour window, the script perfectly masquerades as a normal human refreshing their browser, achieving 100% uptime with zero account bans.

### 2. "Lazy Evaluation" Backwards Frame Scanning
Because the contest rules state the code appears at the *end* of the video, processing the entire video chronologically is a waste of time and API calls. 
Instead, the script calculates the total frame count, starts at the absolute final frame, and steps backwards exactly one second at a time. The loop breaks instantly upon finding a code. This achieves near **O(1)** best-case execution time, delivering the code seconds before human viewers even finish watching the video.

### 3. AI Reasoning over Strict Regex
Video editors are unpredictable. If a script relies on a strict Python regex like `TEXT ([A-Z0-9]+) TO 888222`, it completely fails if the editor simply flashes the word `BURRITO` on the screen. 
Instead, we extract the image bytes and send them to Cloudflare's **Llama 3.2 11B Vision** model via their REST API. The LLM is prompted to conceptually identify *any* text that looks like a contest code. 

### 4. Dual-Payload Push Notifications (Human-in-the-Loop)
To optimize the manual texting process, the script sends two simultaneous push notifications via NTFY:
1. **The Safety Net:** The raw, unfiltered text output from the AI (in case the AI provides complex instructions).
2. **The "Sniper" Notification:** A parsed, best-effort extraction of the exact code using a Python stop-word filter. This notification includes an injected `sms:888222` HTTP Action Header, which renders as a 1-tap button on the iOS lock screen that instantly opens the Messages app with the code pre-populated.

## Setup & Usage

1. Clone the repository and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy the `.env.example` file to `.env` and configure your **Cloudflare Account ID**, **API Token**, and **NTFY Webhook URL**.
3. Run the script before the match begins:
   ```bash
   python main.py
   ```
*(The script will automatically sleep and use zero resources until the precise time window defined in `WINDOW_START`).*

## Post-Mortem: 2026 World Cup Live Event

During the live deployment of this system for the 2026 World Cup Final, Instagram implemented an unexpected, undocumented mid-event API block. Specifically, Instagram deprecated the exact GraphQL schema utilized by the open-source scraping library `instaloader`, returning strict `400 Bad Request` errors even for fully authenticated, valid browser sessions. This effectively neutralized the primary polling mechanism minutes before the drop.

### The Failover Attempt
In response to the live outage, an emergency hotfix was deployed mid-game. The polling architecture was completely rewritten to bypass Instagram's frontend API by scraping `imginn.com`, a third-party Instagram mirror. This allowed the script to extract direct `.mp4` download links from Instagram's hidden CDN.

### The Bottleneck
While the CDN bypass successfully circumvented the authentication block, it introduced an unforeseen latency bottleneck. Third-party mirrors rely on aggressive HTML caching to handle their own high traffic loads. As a result, the mirror did not reflect the new Chipotle post until approximately 15 to 30 minutes after it went live on Instagram's native servers. This caching delay caused the scraper to miss the critical 10-minute redemption window.

### Key Takeaways & Next Steps
This failure highlights the inherent risks of relying on undocumented APIs and third-party mirrors during high-stakes, time-sensitive events. For future iterations, the architecture must evolve to eliminate caching dependencies. Proposed solutions include:
1. **Authenticated Proxy Pools**: Maintaining a pool of authenticated Instagram sessions rotated through residential proxies to absorb rate limits without triggering bans.
2. **Headless Browser Automation**: Using Playwright or Puppeteer to interact with the native web client, bypassing API restrictions by simulating genuine user interactions.
3. **Mobile Device Farm**: Utilizing tools like Appium to read the screen of a physical device running the official Instagram app, guaranteeing real-time data access immune to web-based API blocks.
