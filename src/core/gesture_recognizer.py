"""Gesture recognition - Optimized for distance and stability."""

from enum import Enum, auto
from typing import Optional, Dict, List, Callable, Set
from dataclasses import dataclass
from collections import deque
import time

from .detector import HandData


class GestureType(Enum):
    """Simplified gesture types."""
    UNKNOWN = auto()
    FIST = auto()
    OPEN_PALM = auto()
    POINTING = auto()
    PINCH = auto()


@dataclass
class GestureEvent:
    """A gesture event."""
    gesture: GestureType
    hand: HandData
    trigger_type: str
    timestamp: float
    position: Optional[tuple] = None
    movement: Optional[tuple] = None


class GestureRecognizer:
    """Recognize gestures - Distance adaptive."""
    
    def __init__(
        self,
        history_size: int = 5,
        hold_threshold: float = 0.05,
        pinch_threshold_ratio: float = 0.15  # Relative to palm size
    ):
        self.history_size = history_size
        self.hold_threshold = hold_threshold
        self.pinch_threshold_ratio = pinch_threshold_ratio
        
        self.gesture_history: Dict[str, deque] = {}
        self.current_gestures: Dict[str, GestureType] = {}
        self.gesture_start_time: Dict[str, float] = {}
        
        self.on_gesture_enter: Optional[Callable[[GestureEvent], None]] = None
        self.on_gesture_hold: Optional[Callable[[GestureEvent], None]] = None
        self.on_gesture_exit: Optional[Callable[[GestureEvent], None]] = None
        
        self.last_positions: Dict[str, tuple] = {}
        self.smoothed_positions: Dict[str, tuple] = {}
        self.position_alpha = 0.3
        
        self.enabled_gestures: Set[GestureType] = {
            GestureType.FIST, GestureType.OPEN_PALM, 
            GestureType.POINTING, GestureType.PINCH
        }
    
    def set_enabled_gestures(self, gestures: List[GestureType]):
        self.enabled_gestures = set(gestures)
    
    def enable_gesture(self, gesture: GestureType, enabled: bool = True):
        if enabled:
            self.enabled_gestures.add(gesture)
        else:
            self.enabled_gestures.discard(gesture)
    
    def recognize(self, hand_data: HandData, hand_id: str = "0") -> Optional[GestureEvent]:
        """Recognize gesture with distance adaptation."""
        gesture = self._classify_gesture(hand_data)
        current_time = time.time()
        
        if hand_id not in self.gesture_history:
            self.gesture_history[hand_id] = deque(maxlen=self.history_size)
            self.current_gestures[hand_id] = GestureType.UNKNOWN
            self.gesture_start_time[hand_id] = current_time
            self.smoothed_positions[hand_id] = (hand_data.index_tip.x, hand_data.index_tip.y)
        
        history = self.gesture_history[hand_id]
        prev_gesture = self.current_gestures[hand_id]
        
        history.append((gesture, current_time))
        smoothed_gesture = self._smooth_gesture(history)
        
        if smoothed_gesture not in self.enabled_gestures:
            smoothed_gesture = GestureType.UNKNOWN
        
        # Position smoothing
        raw_position = (hand_data.index_tip.x, hand_data.index_tip.y)
        prev_smoothed = self.smoothed_positions[hand_id]
        smoothed_position = (
            self.position_alpha * raw_position[0] + (1 - self.position_alpha) * prev_smoothed[0],
            self.position_alpha * raw_position[1] + (1 - self.position_alpha) * prev_smoothed[1]
        )
        self.smoothed_positions[hand_id] = smoothed_position
        
        movement = None
        if hand_id in self.last_positions:
            last_pos = self.last_positions[hand_id]
            movement = (smoothed_position[0] - last_pos[0], smoothed_position[1] - last_pos[1])
        self.last_positions[hand_id] = smoothed_position
        
        event = None
        
        if smoothed_gesture != prev_gesture:
            if prev_gesture != GestureType.UNKNOWN:
                event = GestureEvent(
                    gesture=prev_gesture,
                    hand=hand_data,
                    trigger_type='exit',
                    timestamp=current_time,
                    position=smoothed_position,
                    movement=movement
                )
                if self.on_gesture_exit:
                    self.on_gesture_exit(event)
            
            if smoothed_gesture != GestureType.UNKNOWN:
                event = GestureEvent(
                    gesture=smoothed_gesture,
                    hand=hand_data,
                    trigger_type='enter',
                    timestamp=current_time,
                    position=smoothed_position,
                    movement=movement
                )
                self.current_gestures[hand_id] = smoothed_gesture
                self.gesture_start_time[hand_id] = current_time
                if self.on_gesture_enter:
                    self.on_gesture_enter(event)
        else:
            if smoothed_gesture != GestureType.UNKNOWN:
                hold_duration = current_time - self.gesture_start_time[hand_id]
                if hold_duration >= self.hold_threshold:
                    event = GestureEvent(
                        gesture=smoothed_gesture,
                        hand=hand_data,
                        trigger_type='hold',
                        timestamp=current_time,
                        position=smoothed_position,
                        movement=movement
                    )
                    if self.on_gesture_hold:
                        self.on_gesture_hold(event)
        
        return event
    
    def _get_palm_size(self, hand: HandData) -> float:
        """Get palm size for distance-adaptive thresholds."""
        wrist = hand.wrist
        middle_base = hand.landmarks[9]  # Middle finger MCP
        
        # Palm width (wrist to middle finger base)
        palm_height = ((wrist.x - middle_base.x)**2 + (wrist.y - middle_base.y)**2) ** 0.5
        
        # Also consider hand width (thumb base to pinky base)
        thumb_base = hand.landmarks[2]
        pinky_base = hand.landmarks[17]
        palm_width = ((thumb_base.x - pinky_base.x)**2 + (thumb_base.y - pinky_base.y)**2) ** 0.5
        
        return (palm_height + palm_width) / 2
    
    def _classify_gesture(self, hand: HandData) -> GestureType:
        """Classify with distance-adaptive thresholds."""
        # Get palm size for adaptive thresholds
        palm_size = self._get_palm_size(hand)
        if palm_size < 0.01:  # Too small, use default
            palm_size = 0.1
        
        fingers = {
            'thumb': hand.is_finger_extended('thumb'),
            'index': hand.is_finger_extended('index'),
            'middle': hand.is_finger_extended('middle'),
            'ring': hand.is_finger_extended('ring'),
            'pinky': hand.is_finger_extended('pinky')
        }
        
        # Distance-adaptive pinch detection
        thumb_tip = hand.landmarks[4]
        index_tip = hand.landmarks[8]
        thumb_index_dist = ((thumb_tip.x - index_tip.x)**2 + (thumb_tip.y - index_tip.y)**2) ** 0.5
        
        # Pinch threshold adapts to hand size
        adaptive_pinch_threshold = palm_size * self.pinch_threshold_ratio
        if thumb_index_dist < adaptive_pinch_threshold:
            return GestureType.PINCH
        
        # Count extended fingers with tolerance for distance
        extended_count = sum(1 for extended in fingers.values() if extended)
        
        # FIST: 0 fingers extended (strict for distance)
        if extended_count == 0:
            return GestureType.FIST
        
        # OPEN_PALM: 4-5 fingers extended
        if extended_count >= 4:
            return GestureType.OPEN_PALM
        
        # POINTING: Index extended, others not
        # More lenient: index must be longest
        if fingers['index']:
            wrist = hand.wrist
            
            # Get all finger tip distances
            tips = [
                (hand.index_tip, 'index'),
                (hand.middle_tip, 'middle'),
                (hand.ring_tip, 'ring'),
                (hand.pinky_tip, 'pinky'),
            ]
            
            distances = []
            for tip, name in tips:
                dist = ((tip.x - wrist.x)**2 + (tip.y - wrist.y)**2) ** 0.5
                distances.append((dist, name))
            
            # Sort by distance
            distances.sort(reverse=True)
            
            # If index is the longest or very close to longest
            if distances[0][1] == 'index':
                return GestureType.POINTING
            # Or if index is at least 85% of the longest
            if distances[0][0] > 0:
                index_dist = next((d for d, n in distances if n == 'index'), 0)
                if index_dist >= distances[0][0] * 0.85:
                    return GestureType.POINTING
        
        return GestureType.UNKNOWN
    
    def _smooth_gesture(self, history: deque) -> GestureType:
        """Weighted smoothing."""
        if not history:
            return GestureType.UNKNOWN
        
        gesture_counts = {}
        for i, (gesture, _) in enumerate(history):
            weight = i + 1
            gesture_counts[gesture] = gesture_counts.get(gesture, 0) + weight
        
        return max(gesture_counts, key=gesture_counts.get)
    
    def reset(self, hand_id: Optional[str] = None):
        if hand_id is None:
            self.gesture_history.clear()
            self.current_gestures.clear()
            self.gesture_start_time.clear()
            self.last_positions.clear()
            self.smoothed_positions.clear()
        else:
            self.gesture_history.pop(hand_id, None)
            self.current_gestures.pop(hand_id, None)
            self.gesture_start_time.pop(hand_id, None)
            self.last_positions.pop(hand_id, None)
            self.smoothed_positions.pop(hand_id, None)
    
    def get_gesture_name(self, gesture: GestureType) -> str:
        names = {
            GestureType.UNKNOWN: "未知",
            GestureType.FIST: "拳头",
            GestureType.OPEN_PALM: "张开",
            GestureType.POINTING: "指向",
            GestureType.PINCH: "捏合",
        }
        return names.get(gesture, "未知")
    
    def get_all_gestures(self) -> List[tuple]:
        return [(g, self.get_gesture_name(g)) for g in GestureType if g != GestureType.UNKNOWN]
