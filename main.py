import cv2
import numpy as np
import mediapipe as mp
import math
import time
import os
from datetime import datetime

# ============================================================
#   RIZWAN'S GESTURE WHITEBOARD — PRO EDITION
#   GitHub: rizz01107 | LinkedIn: rizz01107
# ============================================================

# --- MediaPipe Setup ---
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.85,
    min_tracking_confidence=0.8
)

# --- Constants ---
W, H = 1280, 720
HEADER_H = 100
FOOTER_H = 40
SAVE_DIR = "saved_drawings"
os.makedirs(SAVE_DIR, exist_ok=True)

# --- Camera ---
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
cap.set(cv2.CAP_PROP_FPS, 60)

if not cap.isOpened():
    print("[ERROR] Camera not found. Check connection.")
    exit()

# --- State Variables ---
canvas = np.zeros((H, W, 3), np.uint8)
undo_stack = []            # list of canvas snapshots
x_old, y_old = 0, 0
pTime = 0

# Tool & Color State
COLORS = {
    "Purple":  (200,  50, 255),
    "Blue":    (255, 100,  20),
    "Cyan":    (255, 220,   0),
    "Green":   ( 50, 220,  50),
    "Red":     ( 30,  30, 240),
    "White":   (255, 255, 255),
    "Eraser":  (  0,   0,   0),
}
color_names  = list(COLORS.keys())
draw_color   = COLORS["Purple"]
active_color_idx = 0
brush_size   = 15
MIN_BRUSH    = 3
MAX_BRUSH    = 80

# UI Regions (x1, y1, x2, y2)
TOOL_ZONES = {}

def build_tool_zones():
    """Recompute clickable zones for color swatches."""
    global TOOL_ZONES
    TOOL_ZONES = {}
    n = len(color_names)
    swatch_w = 100
    gap = 14
    total_w = n * swatch_w + (n - 1) * gap
    start_x = (W - total_w) // 2
    for i, name in enumerate(color_names):
        x1 = start_x + i * (swatch_w + gap)
        x2 = x1 + swatch_w
        TOOL_ZONES[name] = (x1, 12, x2, HEADER_H - 12)
    # Save button
    TOOL_ZONES["SAVE"] = (W - 130, 18, W - 10, HEADER_H - 18)
    # Clear button
    TOOL_ZONES["CLEAR"] = (W - 260, 18, W - 140, HEADER_H - 18)

build_tool_zones()

def draw_rounded_rect(img, x1, y1, x2, y2, color, radius=10, filled=True, border_color=None, thickness=2):
    """Draw a rectangle with rounded corners."""
    if filled:
        cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, -1)
        cv2.circle(img, (x1 + radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x1 + radius, y2 - radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y2 - radius), radius, color, -1)
    if border_color:
        cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), border_color, thickness)
        cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), border_color, thickness)
        cv2.circle(img, (x1 + radius, y1 + radius), radius, border_color, thickness)
        cv2.circle(img, (x2 - radius, y1 + radius), radius, border_color, thickness)
        cv2.circle(img, (x1 + radius, y2 - radius), radius, border_color, thickness)
        cv2.circle(img, (x2 - radius, y2 - radius), radius, border_color, thickness)

def draw_header(frame):
    """Render the top HUD."""
    # Dark translucent bar
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (W, HEADER_H), (18, 18, 28), -1)
    cv2.addWeighted(overlay, 0.92, frame, 0.08, 0, frame)

    # Accent line
    cv2.line(frame, (0, HEADER_H), (W, HEADER_H), (80, 40, 200), 2)

    # Color swatches
    for i, name in enumerate(color_names):
        x1, y1, x2, y2 = TOOL_ZONES[name]
        col = COLORS[name]
        is_active = (i == active_color_idx)

        # Swatch background
        bg = (35, 35, 50) if not is_active else (55, 30, 100)
        draw_rounded_rect(frame, x1 - 2, y1 - 2, x2 + 2, y2 + 2, bg, radius=9)

        # Color preview circle
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2 - 6
        cv2.circle(frame, (cx, cy), 16, col, -1)
        if is_active:
            cv2.circle(frame, (cx, cy), 18, (255, 255, 255), 2)

        # Label
        label_col = (220, 220, 255) if is_active else (140, 140, 160)
        font_scale = 0.38
        text_size = cv2.getTextSize(name.upper(), cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)[0]
        tx = cx - text_size[0] // 2
        cv2.putText(frame, name.upper(), (tx, y2 - 2),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, label_col, 1, cv2.LINE_AA)

    # CLEAR button
    cx1, cy1, cx2, cy2 = TOOL_ZONES["CLEAR"]
    draw_rounded_rect(frame, cx1, cy1, cx2, cy2, (40, 20, 20), radius=8)
    draw_rounded_rect(frame, cx1, cy1, cx2, cy2, (0, 0, 0), radius=8, filled=False,
                      border_color=(100, 50, 50), thickness=1)
    cv2.putText(frame, "CLEAR", (cx1 + 18, cy1 + 23),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 80, 80), 1, cv2.LINE_AA)

    # SAVE button
    sx1, sy1, sx2, sy2 = TOOL_ZONES["SAVE"]
    draw_rounded_rect(frame, sx1, sy1, sx2, sy2, (15, 60, 30), radius=8)
    draw_rounded_rect(frame, sx1, sy1, sx2, sy2, (0, 0, 0), radius=8, filled=False,
                      border_color=(30, 130, 60), thickness=1)
    cv2.putText(frame, "SAVE", (sx1 + 22, sy1 + 23),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (60, 200, 100), 1, cv2.LINE_AA)

def draw_footer(frame, fps, mode, thickness, color_name):
    """Render bottom status bar."""
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, H - FOOTER_H), (W, H), (14, 14, 22), -1)
    cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)
    cv2.line(frame, (0, H - FOOTER_H), (W, H - FOOTER_H), (60, 30, 120), 1)

    y = H - FOOTER_H + 26
    cv2.putText(frame, f"FPS: {fps:02d}", (16, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 200, 120), 1, cv2.LINE_AA)
    cv2.putText(frame, f"MODE: {mode}", (120, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 120, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, f"COLOR: {color_name}", (290, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.putText(frame, f"SIZE: {thickness}px", (470, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
    cv2.putText(frame, "[C] Clear  [S] Save  [Z] Undo  [Q] Quit",
                (W - 420, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (90, 90, 110), 1, cv2.LINE_AA)

def fingers_up(lm_list):
    """Return list of which fingers are extended."""
    tips    = [4, 8, 12, 16, 20]
    joints  = [3, 6, 10, 14, 18]
    up = []
    # Thumb (x-axis)
    up.append(1 if lm_list[4][0] < lm_list[3][0] else 0)
    # Other fingers (y-axis, lower y = higher on screen)
    for t, j in zip(tips[1:], joints[1:]):
        up.append(1 if lm_list[t][1] < lm_list[j][1] else 0)
    return up

def point_in_zone(px, py, zone):
    x1, y1, x2, y2 = zone
    return x1 <= px <= x2 and y1 <= py <= y2

def save_canvas():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(SAVE_DIR, f"drawing_{ts}.png")
    cv2.imwrite(path, canvas)
    return path

def push_undo():
    global undo_stack
    undo_stack.append(canvas.copy())
    if len(undo_stack) > 20:
        undo_stack.pop(0)

# --- Notification system ---
notif_text  = ""
notif_timer = 0

def show_notif(text, duration=90):
    global notif_text, notif_timer
    notif_text  = text
    notif_timer = duration

print("\n======================================")
print("  RIZWAN'S GESTURE WHITEBOARD — PRO   ")
print("======================================")
print("  GitHub  : rizz01107")
print("  LinkedIn: rizz01107")
print("======================================")
print("  Controls:")
print("  1 finger  → Draw / select color")
print("  2 fingers → Pinch to pick size")
print("  [C] Clear | [S] Save | [Z] Undo | [Q] Quit")
print("======================================\n")

mode_text = "IDLE"

while cap.isOpened():
    success, frame = cap.read()
    if not success:
        print("[WARNING] Frame dropped, retrying...")
        continue

    frame = cv2.flip(frame, 1)
    rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False
    results = hands.process(rgb)
    rgb.flags.writeable = True

    mode_text = "IDLE"

    if results.multi_hand_landmarks:
        for hand_lms in results.multi_hand_landmarks:

            # Build landmark list in pixel coords
            lm_list = []
            for lm in hand_lms.landmark:
                lm_list.append([int(lm.x * W), int(lm.y * H)])

            f_up = fingers_up(lm_list)

            ix, iy = lm_list[8]   # Index tip
            mx, my = lm_list[12]  # Middle tip
            tx, ty = lm_list[4]   # Thumb tip

            # ── SELECT MODE: index + middle up ──────────────
            if f_up[1] and f_up[2]:
                x_old, y_old = 0, 0
                mode_text = "SELECT"

                # Visual cursor
                cx = (ix + mx) // 2
                cy = (iy + my) // 2
                cv2.circle(frame, (cx, cy), 10, (200, 200, 255), 2)

                # Color zone hit-test
                if iy < HEADER_H:
                    for i, name in enumerate(color_names):
                        if point_in_zone(ix, iy, TOOL_ZONES[name]):
                            draw_color = COLORS[name]
                            active_color_idx = i
                            show_notif(f"Color: {name}")
                    if point_in_zone(ix, iy, TOOL_ZONES["CLEAR"]):
                        push_undo()
                        canvas = np.zeros((H, W, 3), np.uint8)
                        show_notif("Canvas cleared!")
                    if point_in_zone(ix, iy, TOOL_ZONES["SAVE"]):
                        path = save_canvas()
                        show_notif(f"Saved!")

            # ── SIZE MODE: index + middle + ring up (3 fingers) ──
            elif f_up[1] and f_up[2] and f_up[3]:
                mode_text = "RESIZE"
                x_old, y_old = 0, 0
                dist = math.hypot(ix - tx, iy - ty)
                brush_size = int(np.clip(
                    np.interp(dist, [20, 200], [MIN_BRUSH, MAX_BRUSH]),
                    MIN_BRUSH, MAX_BRUSH
                ))

            # ── DRAW MODE: only index up ────────────────────
            elif f_up[1] and not f_up[2]:
                mode_text = "DRAW" if color_names[active_color_idx] != "Eraser" else "ERASE"

                # Use pinch (thumb-index) to adjust brush size live
                dist = math.hypot(ix - tx, iy - ty)
                brush_size = int(np.clip(
                    np.interp(dist, [20, 180], [MIN_BRUSH, MAX_BRUSH]),
                    MIN_BRUSH, MAX_BRUSH
                ))
                thickness = brush_size

                # Skip drawing in header area
                if iy > HEADER_H and iy < H - FOOTER_H:
                    if x_old == 0 and y_old == 0:
                        x_old, y_old = ix, iy

                    if draw_color == (0, 0, 0):  # Eraser
                        cv2.circle(frame, (ix, iy), 40, (200, 200, 200), 2)
                        cv2.line(canvas, (x_old, y_old), (ix, iy), (0, 0, 0), 80)
                    else:
                        cv2.line(canvas, (x_old, y_old), (ix, iy),
                                 draw_color, thickness)

                    # Brush cursor on live feed
                    cv2.circle(frame, (ix, iy), max(thickness // 2, 3),
                               draw_color, 2)
                    x_old, y_old = ix, iy
                else:
                    x_old, y_old = 0, 0
            else:
                x_old, y_old = 0, 0

            # Draw hand skeleton (subtle)
            mp_drawing.draw_landmarks(
                frame, hand_lms, mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(60, 40, 120), thickness=1, circle_radius=2),
                mp_drawing.DrawingSpec(color=(100, 60, 180), thickness=1)
            )

    # --- Merge canvas onto frame ---
    gray_canvas = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
    _, mask_inv = cv2.threshold(gray_canvas, 10, 255, cv2.THRESH_BINARY_INV)
    mask_inv_bgr = cv2.cvtColor(mask_inv, cv2.COLOR_GRAY2BGR)
    frame_bg = cv2.bitwise_and(frame, mask_inv_bgr)
    frame = cv2.bitwise_or(frame_bg, canvas)

    # --- HUD ---
    draw_header(frame)

    cTime = time.time()
    fps_val = int(1 / max(cTime - pTime, 1e-5))
    pTime = cTime
    c_name = color_names[active_color_idx]
    draw_footer(frame, fps_val, mode_text, brush_size, c_name)

    # --- Notification overlay ---
    if notif_timer > 0:
        alpha = min(1.0, notif_timer / 20)
        ov = frame.copy()
        tw = cv2.getTextSize(notif_text, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)[0][0]
        nx = (W - tw - 30) // 2
        ny = H // 2 - 20
        cv2.rectangle(ov, (nx - 15, ny - 35), (nx + tw + 15, ny + 10), (20, 20, 40), -1)
        cv2.addWeighted(ov, alpha * 0.85, frame, 1 - alpha * 0.85, 0, frame)
        cv2.putText(frame, notif_text, (nx, ny),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (180, 140, 255), 2, cv2.LINE_AA)
        notif_timer -= 1

    cv2.imshow("Rizwan's Gesture Whiteboard — Pro Edition", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('c'):
        push_undo()
        canvas = np.zeros((H, W, 3), np.uint8)
        show_notif("Canvas cleared!")
    elif key == ord('s'):
        path = save_canvas()
        show_notif(f"Saved to {SAVE_DIR}/")
    elif key == ord('z'):
        if undo_stack:
            canvas = undo_stack.pop()
            show_notif("Undo!")
        else:
            show_notif("Nothing to undo.")
    elif key == ord(']'):
        brush_size = min(brush_size + 3, MAX_BRUSH)
        show_notif(f"Size: {brush_size}px")
    elif key == ord('['):
        brush_size = max(brush_size - 3, MIN_BRUSH)
        show_notif(f"Size: {brush_size}px")

cap.release()
cv2.destroyAllWindows()
print("\n[Done] Whiteboard closed.")
