# Hand Gesture Video Controller

A smart desktop application that allows you to control your computer using simple, natural hand gestures in front of your webcam. It lets you move the mouse cursor, click on items, scroll through pages, and control media playback (like playing, pausing, adjusting volume, or skipping) without touching your keyboard or mouse.

---

## 🌟 Why This Controller is Unique

Unlike basic hand-tracking scripts that lag, stutter, or shake, this controller has been built from scratch to be **incredibly smooth and responsive**:

1.  **Zero-Lag Performance:** The hand-tracking works in the background on a separate processing thread. This means simulating a mouse click or key press will never cause the camera feed or tracking to stutter.
2.  **Buttery-Smooth Mouse Control:** The cursor uses an intelligent adaptive filter. When you hold your hand still, it filters out camera noise and natural hand tremors so the cursor doesn't shake. When you move your hand quickly, it responds instantly.
3.  **Smart Keystrokes (No Spammed Keys):** The controller uses a built-in state-checker. Toggling play/pause or clicking will trigger **exactly once** per gesture, rather than spamming the command 30 times a second.
4.  **Quiet Background Execution:** The application can run silently in the background! You can hide the camera feed and manage the system directly from the **Windows System Tray** icon next to your computer's clock.

---

## 🎛️ Hand Gestures Cheat Sheet

The controller recognizes these natural visual signatures to trigger computer actions:

| Action | Hand Gesture | How to Use It |
| :--- | :--- | :--- |
| **Move Mouse Cursor** | ☝️ **Index finger up** | Point and move your index finger in the air to control the cursor. |
| **Left Click** | ✌️ **Index & Middle fingers up** | Pinch the two fingers close together in the air to trigger a left-click. |
| **Play / Pause Video** | 🖐️ **All 5 fingers open** | Hold up your full hand to play or pause your video or media player. |
| **Fast Forward** | 👍 **Thumb up only** | Point your thumb out to skip forward. |
| **Rewind** | 🤙 **Pinky up only** | Point your pinky out to rewind. |
| **Volume Up** | 🖐️ **Index, Middle, Ring up** | Hold these three fingers up to steadily increase volume. |
| **Volume Down** | 🖐️ **Index, Middle, Ring, Pinky up** | Hold these four fingers up to steadily decrease volume. |
| **Scroll Down** | 🖐️ **Thumb, Index, Middle up** | Hold up these three fingers to scroll down a page or document. |
| **Scroll Up** | 🖐️ **Middle, Ring, Pinky up** | Hold up these three fingers to scroll up a page or document. |

---

## ⚙️ How to Get Started

### 1. Install Required Python Packages
Ensure you have a webcam connected and Python 3.8 or newer installed on your computer. Open your command prompt or terminal and run:
```bash
pip install opencv-python mediapipe pyautogui pystray Pillow numpy
```

### 2. Start the Controller
Navigate to the project folder and run the main script:
```bash
python main.py
```
*Note: On your very first run, the controller will automatically download Google's official hand-recognition model task file in under 5 seconds. You do not need to set up anything manually.*

---

## 🖥️ Interactive Controls & System Tray

*   **HUD Display:** When active, the camera view displays a sleek overlay showing your current gesture, execution status, and current frame rate (FPS).
*   **System Tray:** You don't need a bulky video feed blocking your screen while watching a movie. Right-click the **green circle target icon** in your Windows taskbar system tray (next to the clock) to:
    *   Hide or Show the camera display window.
    *   Pause or Resume hand gesture tracking.
    *   Safely close the application.
*   **Emergency Stop:** If you ever need to stop the mouse simulator instantly, slide your physical mouse cursor to the absolute **top-left corner** of your screen. This triggers an instant safety failsafe and pauses simulation. You can also press `q` on your keyboard while focused on the camera window to exit.
