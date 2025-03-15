import cv2
import threading
import time

class CameraCapture:
    """
    Decoupled asynchronous webcam capture thread.
    Prevents OpenCV frame-buffer buildup lag by constantly purging the driver-level 
    buffer on a background thread and only exposing the latest frame to the consumer.
    """
    def __init__(self, camera_id=0, width=640, height=480):
        self.camera_id = camera_id
        self.width = width
        self.height = height
        
        # Initialize capture source
        self.cap = cv2.VideoCapture(self.camera_id)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
        self.ret = False
        self.frame = None
        self.running = False
        self.lock = threading.Lock()
        self.thread = None

    def start(self):
        if self.running:
            return self
        
        self.running = True
        self.thread = threading.Thread(target=self._update, name="CameraCaptureThread")
        self.thread.daemon = True
        self.thread.start()
        return self

    def _update(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                time.sleep(0.005)
                continue
            
            # Horizontally mirror the image so gestures act like a physical mirror
            frame = cv2.flip(frame, 1)
            
            with self.lock:
                self.ret = ret
                self.frame = frame

    def read(self):
        """
        Thread-safe method to retrieve the latest frame.
        """
        with self.lock:
            if self.frame is None:
                return False, None
            return self.ret, self.frame.copy()

    def stop(self):
        """
        Gracefully terminates the background capture thread and releases webcam resources.
        """
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        
        if self.cap.isOpened():
            self.cap.release()
