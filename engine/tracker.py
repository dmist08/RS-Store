import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import math
import os
import urllib.request

class HandTracker:
    """
    Direct interface to Google's modern MediaPipe Tasks HandLandmarker SDK (deprecates mp.solutions).
    Ensures complete compatibility with Python 3.13+ by eliminating legacy compiled solutions.
    Includes self-healing pre-trained model downloader and a custom elegant anti-aliased HUD renderer.
    """
    HAND_CONNECTIONS = [
        # Thumb
        (0, 1), (1, 2), (2, 3), (3, 4),
        # Index
        (0, 5), (5, 6), (6, 7), (7, 8),
        # Middle
        (5, 9), (9, 10), (10, 11), (11, 12),
        # Ring
        (9, 13), (13, 14), (14, 15), (15, 16),
        # Pinky
        (13, 17), (17, 18), (18, 19), (19, 20),
        # Palm boundary
        (0, 17)
    ]

    def __init__(self, detection_con=0.75, tracking_con=0.75):
        self.detection_con = detection_con
        self.tracking_con = tracking_con
        
        # Self-healing: Automatically fetch model if missing in workspace
        self.model_path = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
        self._ensure_model_exists()

        # Initialize MediaPipe Tasks HandLandmarker
        base_options = python.BaseOptions(model_asset_path=self.model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=self.detection_con,
            min_hand_presence_confidence=self.detection_con,
            min_tracking_confidence=self.tracking_con
        )
        self.detector = vision.HandLandmarker.create_from_options(options)

    def _ensure_model_exists(self):
        """
        Self-healing protocol. Programmatically downloads model binary if not present.
        """
        if not os.path.exists(self.model_path):
            print("[System] hand_landmarker.task not found in workspace.")
            print("[System] Fetching official Google MediaPipe float16 Hand Landmarker model...")
            url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
            
            try:
                # Set user agent to prevent download blocks
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req) as response, open(self.model_path, 'wb') as out_file:
                    out_file.write(response.read())
                print(f"[System] Successfully downloaded model to: {self.model_path}")
            except Exception as e:
                print(f"[Fatal] Failed to download model. Please place it manually. Error: {e}")
                raise e

    def find_hands(self, img, draw=True):
        """
        Processes BGR frame using modern HandLandmarker. Returns structured landmarks and annotated image.
        """
        h, w, c = img.shape
        
        # Modern API requires mp.Image
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
        
        # Synchronous inference on frame image
        results = self.detector.detect(mp_image)
        
        hands_list = []
        
        if results.hand_landmarks:
            for hand_idx, hand_lms in enumerate(results.hand_landmarks):
                # Extract classification (Left/Right)
                handedness = results.handedness[hand_idx][0].category_name
                
                lm_list = []
                for lm in hand_lms:
                    # Convert normalized coordinates to absolute pixel values
                    cx, cy, cz = int(lm.x * w), int(lm.y * h), lm.z
                    lm_list.append((cx, cy, cz))

                # Calculate bounding box
                x_coordinates = [lm[0] for lm in lm_list]
                y_coordinates = [lm[1] for lm in lm_list]
                xmin, xmax = min(x_coordinates), max(x_coordinates)
                ymin, ymax = min(y_coordinates), max(y_coordinates)
                bbox = (xmin, ymin, xmax - xmin, ymax - ymin)

                # Center of palm
                cx, cy = int((xmin + xmax) / 2), int((ymin + ymax) / 2)

                hand_dict = {
                    "lmList": lm_list,
                    "bbox": bbox,
                    "center": (cx, cy),
                    "type": handedness
                }
                hands_list.append(hand_dict)

                if draw:
                    self._draw_custom_landmarks(img, lm_list)

        return hands_list, img

    def _draw_custom_landmarks(self, img, lm_list):
        """
        Custom lightweight hand mesh drawing using anti-aliased OpenCV lines.
        Bypasses deprecated mp.solutions tools completely.
        """
        # Draw elegant connections
        for p1_idx, p2_idx in self.HAND_CONNECTIONS:
            p1 = lm_list[p1_idx]
            p2 = lm_list[p2_idx]
            cv2.line(img, (p1[0], p1[1]), (p2[0], p2[1]), (0, 255, 127), 2, cv2.LINE_AA)

        # Draw joints
        for lm in lm_list:
            cv2.circle(img, (lm[0], lm[1]), 5, (24, 28, 36), -1, cv2.LINE_AA)
            cv2.circle(img, (lm[0], lm[1]), 4, (0, 255, 127), -1, cv2.LINE_AA)

    def get_fingers_up(self, hand):
        """
        Geometric finger state classifier.
        """
        lm_list = hand["lmList"]
        hand_type = hand["type"]
        fingers = []

        # Thumb: check relative x coordinate
        # Mirroring changes horizontal coordinates; assumes webcam is mirrored
        if hand_type == "Right":
            if lm_list[4][0] < lm_list[3][0]:
                fingers.append(1)
            else:
                fingers.append(0)
        else:
            if lm_list[4][0] > lm_list[3][0]:
                fingers.append(1)
            else:
                fingers.append(0)

        # Other 4 fingers: TIP (8,12,16,20) vs PIP (6,10,14,18)
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]

        for tip, pip in zip(tips, pips):
            if lm_list[tip][1] < lm_list[pip][1]:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers

    @staticmethod
    def get_distance(p1, p2):
        """
        Calculates the Euclidean distance between two pixel coordinates.
        """
        x1, y1 = p1[0], p1[1]
        x2, y2 = p2[0], p2[1]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        distance = math.hypot(x2 - x1, y2 - y1)
        return distance, (cx, cy)
