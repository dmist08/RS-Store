import cv2
import threading
import time
import os
import sys

# Ensure dependencies are clean and output helpful feedback if missing
try:
    import numpy as np
    import pyautogui
    import mediapipe as mp
    import pystray
    from PIL import Image, ImageDraw
except ImportError as e:
    print(f"\n[Error] Missing dependency: {e}")
    print("Please install the required packages using:")
    print("pip install opencv-python mediapipe pyautogui pystray Pillow\n")
    sys.exit(1)

from engine.pipeline import CameraCapture
from engine.tracker import HandTracker
from engine.controller import GestureController

class GestureControllerApp:
    """
    Main Orchestrator. Coordinates the multi-threaded camera thread, the MediaPipe
    hand tracker, the input injector, and the Windows system tray lifecycle interface.
    """
    def __init__(self):
        self.camera = CameraCapture(camera_id=0, width=640, height=480)
        self.tracker = HandTracker(detection_con=0.75, tracking_con=0.75)
        
        # State control
        self.active = True
        self.show_view = True
        self.running = False
        
        # Background worker thread
        self.worker_thread = None
        self.tray_icon = None

    def create_tray_icon(self):
        """
        Generates a custom modern system tray icon in-memory using PIL.
        Avoids dependency on absolute filesystem assets.
        """
        width, height = 645, 645
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        dc = ImageDraw.Draw(image)
        
        # Draw a stylish futuristic gesture-control target ring
        dc.ellipse([40, 40, width - 40, height - 40], fill=(24, 28, 36, 255), outline=(0, 255, 127, 255), width=30)
        dc.ellipse([180, 180, width - 180, height - 180], fill=(0, 255, 127, 255))
        
        # Dynamic menu creation
        menu = pystray.Menu(
            pystray.MenuItem("Toggle Active Status", self.toggle_active, checked=lambda item: self.active),
            pystray.MenuItem("Show Camera View", self.toggle_view, checked=lambda item: self.show_view),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", self.exit_app)
        )
        
        self.tray_icon = pystray.Icon("gesture_controller", image, "Hand Gesture Video Controller", menu)

    def toggle_active(self, icon, item):
        self.active = not self.active
        print(f"[System] Gesture execution set to: {self.active}")

    def toggle_view(self, icon, item):
        self.show_view = not self.show_view
        if not self.show_view:
            # Force close open OpenCV display window immediately
            cv2.destroyAllWindows()
        print(f"[System] Camera display window set to: {self.show_view}")

    def start(self):
        """
        Launches the background processing worker and starts the system tray event loop.
        """
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, name="GestureWorker")
        self.worker_thread.daemon = True
        self.worker_thread.start()
        
        # Starts the system tray event loop (blocks the main thread as required by Windows OS hooks)
        self.create_tray_icon()
        self.tray_icon.run()

    def _worker_loop(self):
        """
        Dedicated Worker Thread. Continually consumes mirrored camera frames, runs MediaPipe
        inference, performs classification, and invokes coordinate filters.
        """
        print("[System] Asynchronous pipeline worker initialized.")
        self.camera.start()
        
        try:
            screen_w, screen_h = pyautogui.size()
        except Exception:
            screen_w, screen_h = 1920, 1080  # Default fallback
            
        controller = GestureController(screen_w, screen_h, self.camera.width, self.camera.height)
        prev_time = 0

        while self.running:
            success, img = self.camera.read()
            if not success or img is None:
                time.sleep(0.005)
                continue

            hands, img = self.tracker.find_hands(img, draw=self.show_view)
            status_text = "Idle"
            pointer_pos = None

            if hands:
                hand = hands[0]
                fingers = self.tracker.get_fingers_up(hand)
                status_text, pointer_pos = controller.process_gesture(fingers, hand, is_active=self.active)
            elif not self.active:
                status_text = "Suspended"

            if self.show_view:
                # 1. Overlay a sleek semitransparent HUD dashboard
                # Create a darkened header strip for readability
                overlay = img.copy()
                cv2.rectangle(overlay, (0, 0), (self.camera.width, 95), (20, 24, 33), -1)
                cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

                # 2. Render status text and performance metrics
                # Calculate processing frame rate
                curr_time = time.time()
                fps = 1 / (curr_time - prev_time) if (curr_time - prev_time) > 0 else 30
                prev_time = curr_time

                cv2.putText(img, f"ENGINE: Gesture Controller v1.0", (20, 32), cv2.FONT_HERSHEY_DUPLEX, 0.6, (0, 255, 127), 1, cv2.LINE_AA)
                cv2.putText(img, f"GESTURE: {status_text.upper()}", (20, 60), cv2.FONT_HERSHEY_DUPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.putText(img, f"SYSTEM: {'ACTIVE' if self.active else 'SUSPENDED'}", (20, 80), cv2.FONT_HERSHEY_DUPLEX, 0.5, (0, 255, 255) if self.active else (0, 0, 255), 1, cv2.LINE_AA)
                cv2.putText(img, f"PERF: {int(fps)} FPS", (self.camera.width - 150, 32), cv2.FONT_HERSHEY_DUPLEX, 0.5, (0, 255, 127), 1, cv2.LINE_AA)

                # Draw margin limits for mouse mapping coordinates
                margin = controller.margin
                cv2.rectangle(img, (margin, margin), (self.camera.width - margin, self.camera.height - margin), (255, 0, 255), 1)
                
                # Render sub-pixel filtered pointer coordinates for testing
                if pointer_pos and (status_text == "Cursor Movement" or "Hovering" in status_text):
                    # Draw visual verification circle at mapped screen-center projection
                    cx, cy = hand["center"]
                    cv2.circle(img, (lm_list_tip_x := hand["lmList"][8][0], lm_list_tip_y := hand["lmList"][8][1]), 10, (0, 255, 127), -1)

                cv2.imshow("Hand Gesture Video Controller", img)
                
                # Listen to OpenCV keyboard event loop
                key = cv2.waitKey(1)
                if key == ord('q'):
                    self.exit_app(None, None)
                    break
            else:
                # Sleep briefly when camera feed rendering is deactivated to prevent high CPU utilization
                time.sleep(0.01)

        print("[System] Background worker thread clean termination.")

    def exit_app(self, icon, item):
        """
        Gracefully handles system teardown and process exits.
        """
        print("[System] Initiating application shutdown sequence...")
        self.running = False
        self.camera.stop()
        cv2.destroyAllWindows()
        
        if self.tray_icon:
            self.tray_icon.stop()
            
        sys.exit(0)

if __name__ == "__main__":
    app = GestureControllerApp()
    app.start()
