import pyautogui
import time
from engine.filter import OneEuroFilter

# Senior Developer Optimization: Override pyautogui artificial delays
# By default, pyautogui inserts 100ms artificial delay after every call.
pyautogui.PAUSE = 0.0
pyautogui.FAILSAFE = True  # Move mouse to absolute top-left to abort

class GestureController:
    """
    State machine and OS input injector. Handles debouncing, edge-triggered
    events, rate-limiting, and dual One-Euro coordinate filtering.
    """
    def __init__(self, screen_w, screen_h, frame_w, frame_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.frame_w = frame_w
        self.frame_h = frame_h
        
        # Frame reduction margin (deadzone padding to allow reaching screen corners easily)
        self.margin = 80
        
        # Dual One-Euro Filters for x and y cursor coordinates
        # Optimized constants for low jitter (min_cutoff) and low latency (beta)
        self.filter_x = OneEuroFilter(min_cutoff=1.5, beta=0.01)
        self.filter_y = OneEuroFilter(min_cutoff=1.5, beta=0.01)

        # Mouse click state tracking (pinch edge-triggering)
        self.is_pinched = False
        
        # Debounce and Cooldown trackers for discrete actions
        self.last_action_times = {}
        self.gesture_frame_counts = {}
        self.active_stable_gesture = None
        self.debounce_threshold = 4  # Frames required to confirm a gesture

    def process_gesture(self, fingers, hand_data, is_active=True):
        """
        Main entry point. Translates finger states and spatial landmark coordinates
        into rate-limited OS input signals.
        """
        if not is_active:
            return "Paused", None

        lm_list = hand_data["lmList"]
        
        # 1. State Debouncing Engine
        finger_signature = tuple(fingers)
        if finger_signature not in self.gesture_frame_counts:
            self.gesture_frame_counts = {finger_signature: 1}
        else:
            self.gesture_frame_counts = {finger_signature: self.gesture_frame_counts.get(finger_signature, 0) + 1}
            
        # If this gesture is stable for N frames, promote it
        if self.gesture_frame_counts[finger_signature] >= self.debounce_threshold:
            if self.active_stable_gesture != finger_signature:
                self.active_stable_gesture = finger_signature
                # Reset count for other signatures to clear history
                self.gesture_frame_counts = {finger_signature: self.debounce_threshold}
        else:
            # If the current frame doesn't match the active stable gesture, don't execute actions yet
            # except cursor control which requires zero-delay responsiveness
            if finger_signature != (0, 1, 0, 0, 0) and finger_signature != (0, 1, 1, 0, 0):
                return "Debouncing", None

        # 2. Gesture Dispatcher
        sig = self.active_stable_gesture
        
        # --- A. Cursor Movement (Index up only) ---
        if fingers == [0, 1, 0, 0, 0]:
            # Raw index finger tip coordinates
            x1, y1 = lm_list[8][0], lm_list[8][1]
            
            # Apply One-Euro filter to raw inputs
            filt_x = self.filter_x(x1)
            filt_y = self.filter_y(y1)
            
            # Map camera frame coordinates (with margins) to absolute screen dimensions
            screen_x = self._interpolate(filt_x, self.margin, self.frame_w - self.margin, 0, self.screen_w)
            screen_y = self._interpolate(filt_y, self.margin, self.frame_h - self.margin, 0, self.screen_h)
            
            # Smoothly position mouse cursor
            pyautogui.moveTo(int(screen_x), int(screen_y))
            return "Cursor Movement", (int(screen_x), int(screen_y))

        # --- B. Mouse Click (Index & Middle up with Pinch) ---
        elif fingers == [0, 1, 1, 0, 0]:
            x1, y1 = lm_list[8][0], lm_list[8][1]
            x2, y2 = lm_list[12][0], lm_list[12][1]
            
            # Use filter on cursor coordinate as well so mouse moves while hovering to click
            filt_x = self.filter_x(x1)
            filt_y = self.filter_y(y1)
            screen_x = self._interpolate(filt_x, self.margin, self.frame_w - self.margin, 0, self.screen_w)
            screen_y = self._interpolate(filt_y, self.margin, self.frame_h - self.margin, 0, self.screen_h)
            pyautogui.moveTo(int(screen_x), int(screen_y))

            # Calculate pinch distance
            dx = x2 - x1
            dy = y2 - y1
            dist = (dx*dx + dy*dy) ** 0.5
            
            if dist < 32:
                if not self.is_pinched:
                    pyautogui.click()
                    self.is_pinched = True
                    return "Mouse Click (Triggered)", (int(screen_x), int(screen_y))
            else:
                self.is_pinched = False
            return "Hovering (Pinch to Click)", (int(screen_x), int(screen_y))

        # Reset pinch state if not in clicking gesture
        self.is_pinched = False

        # --- C. Play / Pause (All fingers up) ---
        if sig == (1, 1, 1, 1, 1):
            if self._trigger_discrete("play_pause", cooldown=0.8):
                pyautogui.press('space')
                return "Play / Pause", None

        # --- D. Fast Forward (Thumb up only) ---
        elif sig == (1, 0, 0, 0, 0):
            if self._trigger_discrete("fast_forward", cooldown=0.6):
                pyautogui.press('right')
                return "Fast Forward", None

        # --- E. Rewind (Pinky up only) ---
        elif sig == (0, 0, 0, 0, 1):
            if self._trigger_discrete("rewind", cooldown=0.6):
                pyautogui.press('left')
                return "Rewind", None

        # --- F. Volume Control (Index, Middle, Ring up) ---
        elif sig == (0, 1, 1, 1, 0):
            # Volume Up: Continuous rate-limited action (every 120ms)
            if self._trigger_discrete("volume_up", cooldown=0.12):
                pyautogui.hotkey('shift', 'up')
                return "Volume Up", None

        # --- G. Volume Control (Index, Middle, Ring, Pinky up) ---
        elif sig == (0, 1, 1, 1, 1):
            # Volume Down: Continuous rate-limited action (every 120ms)
            if self._trigger_discrete("volume_down", cooldown=0.12):
                pyautogui.hotkey('shift', 'down')
                return "Volume Down", None

        # --- H. Scroll Down (Thumb, Index, Middle up) ---
        elif sig == (1, 1, 1, 0, 0):
            # Scroll Down: Continuous rate-limited action (every 60ms)
            if self._trigger_discrete("scroll_down", cooldown=0.06):
                pyautogui.scroll(-80)
                return "Scroll Down", None

        # --- I. Scroll Up (Middle, Ring, Pinky up) ---
        elif sig == (0, 0, 1, 1, 1):
            # Scroll Up: Continuous rate-limited action (every 60ms)
            if self._trigger_discrete("scroll_up", cooldown=0.06):
                pyautogui.scroll(80)
                return "Scroll Up", None

        return "Idle / No Active Gesture", None

    def _trigger_discrete(self, action_name, cooldown):
        """
        Helper to enforce cooldown constraints on both edge-triggered and continuous operations.
        """
        now = time.time()
        last_triggered = self.last_action_times.get(action_name, 0)
        if now - last_triggered >= cooldown:
            self.last_action_times[action_name] = now
            return True
        return False

    @staticmethod
    def _interpolate(val, in_min, in_max, out_min, out_max):
        """
        Linearly interpolates a value between ranges, clamping to output boundaries.
        """
        if in_min == in_max:
            return out_min
        
        # Clamp input
        clamped = max(in_min, min(val, in_max))
        # Perform interpolation
        mapped = out_min + (float(clamped - in_min) / float(in_max - in_min)) * (out_max - out_min)
        return mapped
