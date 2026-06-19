# ✋ Gesture Whiteboard — Pro Edition

**Draw in the air using your hand. No mouse. No stylus. Just your fingers.**

Built with OpenCV + MediaPipe — real-time hand tracking at 60 FPS.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8-green?style=flat-square)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)

---

## Demo

| Gesture | Action |
|---|---|
| ☝️ 1 finger | Draw / paint |
| ✌️ 2 fingers | Select color or tool |
| 👌 Pinch (thumb+index) | Control brush size dynamically |

---

## Features

- 🎨 **7 colors** — Purple, Blue, Cyan, Green, Red, White, Eraser
- 📏 **Dynamic brush size** via thumb-index pinch distance
- ↩️ **Undo** (up to 20 steps) — press `Z`
- 💾 **Save drawing** as PNG — press `S` or gesture on Save button
- 🧹 **Clear canvas** — press `C` or gesture on Clear button
- 🖥️ **Live FPS + mode + color display** in HUD
- 🤚 **Hand skeleton overlay** for precise visual feedback
- 📢 **On-screen notifications** for every action

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/rizz01107/gesture-whiteboard.git
cd gesture-whiteboard

# 2. Install deps
pip install -r requirements.txt

# 3. Run
python main.py
```

> Requires a webcam. Tested on Python 3.9–3.12, Windows & Ubuntu.

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Q` | Quit |
| `C` | Clear canvas |
| `S` | Save drawing |
| `Z` | Undo last stroke |

---

## How It Works

1. **MediaPipe Hands** detects 21 hand landmarks per frame
2. Finger state (up/down) is computed from tip vs joint Y-coordinates
3. **Draw mode** = only index finger up → stroke on persistent canvas
4. **Select mode** = index + middle up → hover over color swatches
5. **Brush size** = real-time thumb-index distance mapped to px range
6. Canvas is composited onto live feed via bitwise masking

---

## Project Structure

```
gesture-whiteboard/
├── main.py             # Core application
├── requirements.txt    # Dependencies
├── saved_drawings/     # Auto-created; PNGs saved here
└── README.md
```

---

## Skills Demonstrated

`Computer Vision` · `Hand Gesture Recognition` · `Real-Time Processing`  
`MediaPipe` · `OpenCV` · `NumPy` · `Python OOP`

---

## Author

**Muhammad Rizwan**  
AI/ml Engineer  

[GitHub](https://github.com/rizz01107) · [LinkedIn](https://linkedin.com/in/rizz01107)

