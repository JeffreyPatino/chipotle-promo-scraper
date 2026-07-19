# Chipotle Promo Scraper

## Overview
A high-performance, locally-run Python scraper designed to instantly extract text-to-win promo codes from Instagram videos using Cloudflare Workers AI and OpenCV. Built specifically for the 2026 World Cup Final drop.

## Current Track
**Track 1: Portfolio Piece**

## Problem Statement
Chipotle drops text-to-win codes in videos where only the first 100,000 to text the code win. Humans cannot watch the video and text fast enough. Standard cloud scraping fails because Instagram aggressively blocks data center IPs. 

## Tech Stack
- **Python:** For local execution (residential IP) and OpenCV video processing.
- **Cloudflare Workers AI (`llama-3.2-11b-vision-instruct`):** For cheap, robust OCR/vision conceptual parsing over strict regexes.
- **NTFY:** For push notifications with custom HTTP headers that create a 1-tap `sms:` deep link.
- **Instaloader:** For fetching Instagram metadata and downloading posts anonymously.

## Architecture
- `main.py`: Local polling loop that wakes up at a specific time and checks for new posts.
- `video_processor.py`: OpenCV scans the MP4 backwards and sends frames to Cloudflare AI.
- `notifier.py`: NLP filtering and firing dual-payload push notifications to NTFY.

## Status
Deployed for the July 19, 2026 World Cup Final. The live deployment failed due to unexpected, event-specific Instagram API blocks and third-party mirror caching latency. The project is now in a post-mortem state, thoroughly documented in the README as a Track 1 Portfolio Piece.

## Key Decisions
- **Local execution:** To bypass Instagram IP bans.
- **Backwards scanning:** To achieve near O(1) execution time since the code is at the end of the video.
- **AI over Regex:** To prevent failing if the video editor gets creative with the code's presentation.
- **Dual NTFY push notifications:** Instead of Twilio, to enable 1-tap SMS deep links directly on the iOS lock screen.
