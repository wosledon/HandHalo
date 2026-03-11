"""Hand detection using MediaPipe Hands."""

import cv2
import mediapipe as mp
from mediapipe.tasks.python.vision import HandLandmarker, HandLandmarkerOptions, RunningMode
from mediapipe.tasks.python.core.base_options import BaseOptions
import numpy as np
from typing import List, Dict, Optional, Tuple, Callable
from dataclasses import dataclass
import urllib.request
import os


@dataclass
class HandLandmark:
    """Represents a single hand landmark."""
    x: float  # Normalized [0, 1]
    y: float  # Normalized [0, 1]
    z: float  # Relative depth
    visibility: float = 1.0
    
    def to_pixel(self, width: int, height: int, mirror: bool = False) -> Tuple[int, int]:
        """Convert normalized coordinates to pixel coordinates."""
        x = self.x
        if mirror:
            x = 1.0 - x
        return int(x * width), int(self.y * height)


@dataclass
class HandData:
    """Complete hand tracking data."""
    landmarks: List[HandLandmark]
    handedness: str  # 'Left' or 'Right'
    confidence: float
    
    # 21 landmarks indices
    WRIST = 0
    THUMB_TIP = 4
    INDEX_TIP = 8
    MIDDLE_TIP = 12
    RING_TIP = 16
    PINKY_TIP = 20
    
    @property
    def wrist(self) -> HandLandmark:
        return self.landmarks[self.WRIST]
    
    @property
    def thumb_tip(self) -> HandLandmark:
        return self.landmarks[self.THUMB_TIP]
    
    @property
    def index_tip(self) -> HandLandmark:
        return self.landmarks[self.INDEX_TIP]
    
    @property
    def middle_tip(self) -> HandLandmark:
        return self.landmarks[self.MIDDLE_TIP]
    
    @property
    def ring_tip(self) -> HandLandmark:
        return self.landmarks[self.RING_TIP]
    
    @property
    def pinky_tip(self) -> HandLandmark:
        return self.landmarks[self.PINKY_TIP]
    
    def get_finger_points(self, finger_name: str) -> List[HandLandmark]:
        """Get all points for a specific finger."""
        finger_indices = {
            'thumb': [1, 2, 3, 4],
            'index': [5, 6, 7, 8],
            'middle': [9, 10, 11, 12],
            'ring': [13, 14, 15, 16],
            'pinky': [17, 18, 19, 20]
        }
        indices = finger_indices.get(finger_name.lower(), [])
        return [self.landmarks[i] for i in indices]
    
    def distance(self, idx1: int, idx2: int) -> float:
        """Calculate Euclidean distance between two landmarks."""
        p1 = self.landmarks[idx1]
        p2 = self.landmarks[idx2]
        return np.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)
    
    def is_finger_extended(self, finger_name: str) -> bool:
        """Check if a finger is extended (straight)."""
        finger_tips = {
            'thumb': (4, 2),
            'index': (8, 6),
            'middle': (12, 10),
            'ring': (16, 14),
            'pinky': (20, 18)
        }
        
        if finger_name.lower() == 'thumb':
            tip_idx, _ = finger_tips['thumb']
            return self.distance(self.WRIST, tip_idx) > 0.2
        
        tip_idx, pip_idx = finger_tips.get(finger_name.lower(), (0, 0))
        wrist_to_tip = self.distance(self.WRIST, tip_idx)
        wrist_to_pip = self.distance(self.WRIST, pip_idx)
        return wrist_to_tip > wrist_to_pip


class HandDetector:
    """Hand detection using MediaPipe Hands."""
    
    HAND_CONNECTIONS = [
        (0, 1), (0, 5), (0, 9), (0, 13), (0, 17),
        (1, 2), (2, 3), (3, 4),
        (5, 6), (6, 7), (7, 8),
        (9, 10), (10, 11), (11, 12),
        (13, 14), (14, 15), (15, 16),
        (17, 18), (18, 19), (19, 20),
        (1, 5), (5, 9), (9, 13), (13, 17)
    ]
    
    FINGER_COLORS = {
        'wrist': (0, 0, 255),
        'thumb': (0, 255, 0),
        'index': (255, 0, 0),
        'middle': (0, 255, 255),
        'ring': (255, 0, 255),
        'pinky': (255, 255, 0),
    }
    
    MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
    
    def __init__(
        self,
        static_image_mode: bool = False,
        max_num_hands: int = 2,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.5
    ):
        self.static_image_mode = static_image_mode
        self.max_num_hands = max_num_hands
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        
        self.model_path = self._get_model_path()
        
        base_options = BaseOptions(model_asset_path=self.model_path)
        
        options = HandLandmarkerOptions(
            base_options=base_options,
            num_hands=max_num_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_tracking_confidence,
            min_tracking_confidence=min_tracking_confidence,
            running_mode=RunningMode.VIDEO if not static_image_mode else RunningMode.IMAGE
        )
        
        self.detector = HandLandmarker.create_from_options(options)
        self.frame_count = 0
        
        self.on_detection: Optional[Callable[[List[HandData]], None]] = None
    
    def _get_model_path(self) -> str:
        """Get or download the hand landmarker model."""
        model_dir = os.path.expanduser("~/.handhalo/models")
        os.makedirs(model_dir, exist_ok=True)
        
        model_path = os.path.join(model_dir, "hand_landmarker.task")
        
        if not os.path.exists(model_path):
            print(f"Downloading hand landmarker model...")
            try:
                urllib.request.urlretrieve(self.MODEL_URL, model_path)
                print(f"Model downloaded to {model_path}")
            except Exception as e:
                print(f"Failed to download model: {e}")
                raise
        
        return model_path
    
    def detect(self, frame: np.ndarray) -> List[HandData]:
        """Detect hands in a frame."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        if self.static_image_mode:
            result = self.detector.detect(mp_image)
        else:
            self.frame_count += 1
            result = self.detector.detect_for_video(mp_image, self.frame_count)
        
        hands_data = []
        
        if result.hand_landmarks:
            for landmarks_proto, handedness in zip(result.hand_landmarks, result.handedness):
                hand_landmarks = []
                for lm in landmarks_proto:
                    hand_landmarks.append(HandLandmark(
                        x=lm.x,
                        y=lm.y,
                        z=lm.z,
                        visibility=1.0
                    ))
                
                hand_label = handedness[0].category_name if handedness else "Unknown"
                confidence = handedness[0].score if handedness else 0.0
                
                # Mirror the handedness label when displaying
                # MediaPipe's Left/Right is from camera's perspective
                # When we mirror the display, we should also flip the label
                
                hand_data = HandData(
                    landmarks=hand_landmarks,
                    handedness=hand_label,
                    confidence=confidence
                )
                hands_data.append(hand_data)
        
        if self.on_detection:
            self.on_detection(hands_data)
        
        return hands_data
    
    def draw_landmarks(
        self,
        frame: np.ndarray,
        hands_data: List[HandData],
        show_skeleton: bool = True,
        show_connections: bool = True,
        show_gesture_name: bool = True,
        mirror: bool = True
    ) -> np.ndarray:
        """Draw hand landmarks on frame."""
        output = frame.copy()
        h, w = output.shape[:2]
        
        for hand_data in hands_data:
            landmarks = hand_data.landmarks
            
            # Draw connections
            if show_connections:
                for connection in self.HAND_CONNECTIONS:
                    start_idx, end_idx = connection
                    start = landmarks[start_idx]
                    end = landmarks[end_idx]
                    
                    start_pt = start.to_pixel(w, h, mirror)
                    end_pt = end.to_pixel(w, h, mirror)
                    
                    color = self._get_connection_color(start_idx, end_idx)
                    cv2.line(output, start_pt, end_pt, color, 2)
            
            # Draw landmarks
            if show_skeleton:
                for idx, lm in enumerate(landmarks):
                    cx, cy = lm.to_pixel(w, h, mirror)
                    color = self._get_landmark_color(idx)
                    radius = 4 if idx in [0, 4, 8, 12, 16, 20] else 3
                    cv2.circle(output, (cx, cy), radius, color, -1)
                    cv2.circle(output, (cx, cy), radius, (255, 255, 255), 1)
            
            # Draw hand info
            if show_gesture_name:
                wrist = landmarks[0]
                cx, cy = wrist.to_pixel(w, h, mirror)
                
                # Flip handedness label for display when mirrored
                display_hand = hand_data.handedness
                if mirror:
                    display_hand = "Right" if hand_data.handedness == "Left" else "Left"
                
                text = f"{display_hand} ({hand_data.confidence:.2f})"
                cv2.putText(
                    output, text, (cx - 50, cy - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2
                )
        
        return output
    
    def _get_connection_color(self, start_idx: int, end_idx: int) -> Tuple[int, int, int]:
        """Get color for a bone connection."""
        if start_idx in [0, 1, 2, 3, 4] or end_idx in [1, 2, 3, 4]:
            if start_idx == 0 or end_idx == 0:
                return self.FINGER_COLORS['wrist']
            return self.FINGER_COLORS['thumb']
        elif start_idx in [5, 6, 7, 8] or end_idx in [5, 6, 7, 8]:
            return self.FINGER_COLORS['index']
        elif start_idx in [9, 10, 11, 12] or end_idx in [9, 10, 11, 12]:
            return self.FINGER_COLORS['middle']
        elif start_idx in [13, 14, 15, 16] or end_idx in [13, 14, 15, 16]:
            return self.FINGER_COLORS['ring']
        else:
            return self.FINGER_COLORS['pinky']
    
    def _get_landmark_color(self, idx: int) -> Tuple[int, int, int]:
        """Get color for a landmark point."""
        if idx == 0:
            return self.FINGER_COLORS['wrist']
        elif idx <= 4:
            return self.FINGER_COLORS['thumb']
        elif idx <= 8:
            return self.FINGER_COLORS['index']
        elif idx <= 12:
            return self.FINGER_COLORS['middle']
        elif idx <= 16:
            return self.FINGER_COLORS['ring']
        else:
            return self.FINGER_COLORS['pinky']
    
    def release(self):
        """Release resources."""
        if hasattr(self, 'detector'):
            self.detector.close()
