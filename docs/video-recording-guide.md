# TWINX Video Recording Guide

## Recommended Tools
- **Screen Recorder:** OBS Studio (free, open-source) or Windows Xbox Game Bar / ShareX.
- **Audio:** USB condenser or headset microphone in a quiet room (48 kHz mono/stereo, `-12 dB` to `-6 dB` peaks).
- **Browser:** Chrome or Edge in Incognito / clean profile (bookmarks bar hidden, no extensions visible).

## Display & Capture Settings
- **Resolution:** `1920 × 1080` (16:9), `30 fps` (or `60 fps` for ultra-smooth chart motion).
- **Browser Zoom:** `100%` (or `110%` if text appears small when embedded on LinkedIn/GitHub).
- **Container / Codec:** MP4 / H.264 (or MKV in OBS remuxed to MP4 after recording).
- **Bitrate:** `8,000 – 12,000 kbps` CBR for crisp dark-UI monospace text and chart lines.

## Pre-Recording Checklist
1. Start backend locally on port `8000` with explicit dev env vars (`APP_ENV=development`, `DEFAULT_ADMIN_PASSWORD`, `DEFAULT_ENGINEER_PASSWORD`).
2. Start frontend (`cd frontend && npm run dev`) on port `5173`.
3. Confirm `WS LIVE` appears in the top header and all 4 digital twins are running smoothly.
4. Close Slack, email, OS notifications, and unrelated browser tabs.
5. Reset all equipment to nominal before recording Scene 2 so health trends start clean.
6. Verify your microphone does not pick up laptop fan noise.
7. Never display real `.env` files, personal passwords, or tokens on screen.

## Recording Tips
- Pause 1–2 seconds before and after clicking navigation items — makes editing cuts effortless.
- Move the mouse smoothly toward elements you mention; avoid frantic circling.
- Record each of the 8 scenes as a separate short clip (`scene1.mkv` ... `scene8.mkv`) so mistakes only require re-recording one 30-second segment.
- Download one PDF report during Scene 7 ahead of time if you want to show the rendered PDF viewer cleanly.
