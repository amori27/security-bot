# Security Surveillance Bot

Motion detection surveillance system with Telegram alerts, video/audio recording, thermal heatmaps, and RTSP stream support.

## Quick Start

```bash
export TELEGRAM_TOKEN="<bot token from @BotFather>"
export TELEGRAM_CHAT_ID="<your chat id>"
export CAMERA_SOURCE=0        # optional: webcam index or RTSP URL
python bot.py
```

### Telegram Commands

- `/status` — System status
- `/photo` — Capture and send current frame
- `/live` — 5-second live loop GIF
- `/cleanup` — Delete recordings older than 7 days
- `/say <text>` — Text-to-speech alert

## How It Works

- **Motion detection** — OpenCV KNN background subtraction with bounding box overlay
- **Recording** — Threaded MP4 video + WAV audio capture
- **Heatmaps** — JET-colormap activity visualization per motion sequence
- **Cleanup** — Automatic 7-day file retention

## Requirements

- Python 3.10+, ffmpeg, webcam or RTSP camera
- Optional: `pyaudio` for audio recording
- Telegram Bot Token and Chat ID

## Tests

```bash
pip install -r requirements.txt pytest
pytest tests/ -q
```

The tests do not need a camera or Telegram credentials.

## License

MIT
