"""Action sequence recognition using sliding window matching."""

from enum import Enum, auto
from typing import Optional, Dict, List, Callable, Tuple, Deque
from dataclasses import dataclass
from collections import deque
import time

from .gesture_recognizer import GestureType, GestureEvent


class ActionType(Enum):
    """Complex action types that require gesture sequences."""
    GRAB = auto()           # 抓握: 张开 -> 拳头 (窗口内)
    RELEASE = auto()        # 释放: 拳头 -> 张开
    CLICK = auto()          # 点击: 捏合快速按下释放


@dataclass
class ActionEvent:
    """An action event triggered by gesture sequence."""
    action: ActionType
    trigger_gesture: GestureType
    hand_id: str
    timestamp: float
    confidence: float  # How well the sequence matched


class ActionRecognizer:
    """Recognize complex actions using sliding window matching."""
    
    def __init__(
        self,
        window_size: int = 15,          # Number of frames to look back
        sequence_timeout: float = 2.0,   # Max time for sequence
        min_sequence_frames: int = 5     # Min frames for a valid sequence
    ):
        self.window_size = window_size
        self.sequence_timeout = sequence_timeout
        self.min_sequence_frames = min_sequence_frames
        
        # Sliding window for each hand: deque of (gesture, timestamp)
        self.windows: Dict[str, deque] = {}
        
        # Track last action time to prevent duplicates
        self.last_action_time: Dict[str, float] = {}
        self.action_cooldown: float = 2.0  # 2 second cooldown
        
        # Callback
        self.on_action: Optional[Callable[[ActionEvent], None]] = None
    
    def update(self, event: GestureEvent, hand_id: str = "0") -> Optional[ActionEvent]:
        """Update action recognition with new gesture event.
        
        Uses sliding window to match gesture sequences.
        """
        current_time = time.time()
        gesture = event.gesture
        
        # Initialize window for new hand
        if hand_id not in self.windows:
            self.windows[hand_id] = deque(maxlen=self.window_size)
            self.last_action_time[hand_id] = 0
        
        window = self.windows[hand_id]
        
        # Add current gesture to window
        window.append({
            'gesture': gesture,
            'timestamp': current_time,
            'trigger_type': event.trigger_type
        })
        
        # Check cooldown
        if current_time - self.last_action_time[hand_id] < self.action_cooldown:
            return None
        
        # Try to match action sequences
        action_event = self._match_sequences(hand_id, current_time)
        
        if action_event:
            self.last_action_time[hand_id] = current_time
            # Clear window after successful match to prevent re-triggering
            self.windows[hand_id].clear()
            if self.on_action:
                self.on_action(action_event)
        
        return action_event
    
    def _match_sequences(self, hand_id: str, current_time: float) -> Optional[ActionEvent]:
        """Match gesture sequences in the sliding window."""
        window = self.windows[hand_id]
        
        if len(window) < self.min_sequence_frames:
            return None
        
        # Convert window to list for easier processing
        frames = list(window)
        
        # Check time window
        time_span = frames[-1]['timestamp'] - frames[0]['timestamp']
        if time_span > self.sequence_timeout:
            return None
        
        # Match GRAB: Need OPEN_PALM followed by FIST
        # Look for transition from OPEN_PALM to FIST in window
        grab_match = self._match_grab(frames)
        if grab_match:
            return ActionEvent(
                action=ActionType.GRAB,
                trigger_gesture=GestureType.FIST,
                hand_id=hand_id,
                timestamp=current_time,
                confidence=grab_match
            )
        
        # Match RELEASE: FIST followed by OPEN_PALM
        release_match = self._match_release(frames)
        if release_match:
            return ActionEvent(
                action=ActionType.RELEASE,
                trigger_gesture=GestureType.OPEN_PALM,
                hand_id=hand_id,
                timestamp=current_time,
                confidence=release_match
            )
        
        # Match CLICK: Quick PINCH enter and exit
        click_match = self._match_click(frames)
        if click_match:
            return ActionEvent(
                action=ActionType.CLICK,
                trigger_gesture=GestureType.PINCH,
                hand_id=hand_id,
                timestamp=current_time,
                confidence=click_match
            )
        
        return None
    
    def _match_grab(self, frames: List[dict]) -> float:
        """Match grab sequence: OPEN_PALM -> FIST with clear transition.
        
        Requires: at least 3 frames of OPEN_PALM followed by at least 3 frames of FIST
        """
        if len(frames) < 6:
            return 0.0
        
        # Find the transition point from OPEN_PALM to FIST
        # Look for consecutive OPEN_PALM followed by consecutive FIST
        
        open_palm_frames = []
        fist_frames = []
        
        for i, f in enumerate(frames):
            if f['gesture'] == GestureType.OPEN_PALM:
                open_palm_frames.append(i)
            elif f['gesture'] == GestureType.FIST:
                fist_frames.append(i)
        
        # Need at least 3 of each
        if len(open_palm_frames) < 3 or len(fist_frames) < 3:
            return 0.0
        
        # Check that OPEN_PALM comes before FIST (transition)
        # Last OPEN_PALM should be before or at the first FIST
        last_open = max(open_palm_frames)
        first_fist = min(fist_frames)
        
        # Require clear transition: last OPEN before first FIST
        if last_open >= first_fist:
            return 0.0
        
        # Check that they're consecutive in time (no big gaps)
        if last_open + 2 < first_fist:
            return 0.0
        
        # Calculate confidence based on ratio
        total = len(frames)
        open_ratio = len(open_palm_frames) / total
        fist_ratio = len(fist_frames) / total
        
        # Good grab has roughly equal parts open and fist
        if open_ratio >= 0.3 and fist_ratio >= 0.3:
            confidence = min(open_ratio, fist_ratio) * 2  # Max 1.0
            return min(1.0, confidence)
        
        return 0.0
    
    def _match_release(self, frames: List[dict]) -> float:
        """Match release sequence: FIST -> OPEN_PALM."""
        if len(frames) < 4:
            return 0.0
        
        mid = len(frames) // 2
        first_half = frames[:mid]
        second_half = frames[mid:]
        
        first_fist = sum(1 for f in first_half if f['gesture'] == GestureType.FIST)
        second_open = sum(1 for f in second_half if f['gesture'] == GestureType.OPEN_PALM)
        
        first_fist_ratio = first_fist / len(first_half) if first_half else 0
        second_open_ratio = second_open / len(second_half) if second_half else 0
        
        if first_fist_ratio >= 0.6 and second_open_ratio >= 0.6:
            confidence = (first_fist_ratio + second_open_ratio) / 2
            return confidence
        
        return 0.0
    
    def _match_click(self, frames: List[dict]) -> float:
        """Match click: Quick PINCH enter and exit."""
        # Need at least 2 frames to detect click
        if len(frames) < 3:
            return 0.0
        
        # Find PINCH frames
        pinch_frames = [f for f in frames if f['gesture'] == GestureType.PINCH]
        
        if len(pinch_frames) < 2:
            return 0.0
        
        # Check duration
        pinch_duration = pinch_frames[-1]['timestamp'] - pinch_frames[0]['timestamp']
        
        # Quick click: 0.05s to 0.4s
        if 0.05 <= pinch_duration <= 0.4:
            confidence = 1.0 - (pinch_duration / 0.4) * 0.3
            return confidence
        
        return 0.0
    
    def reset(self, hand_id: Optional[str] = None):
        """Reset action recognition state."""
        if hand_id is None:
            self.windows.clear()
            self.last_action_time.clear()
        else:
            self.windows.pop(hand_id, None)
            self.last_action_time.pop(hand_id, None)
    
    def get_action_name(self, action: ActionType) -> str:
        """Get human-readable action name."""
        names = {
            ActionType.GRAB: "抓握",
            ActionType.RELEASE: "释放",
            ActionType.CLICK: "点击",
        }
        return names.get(action, "未知")
    
    def get_all_actions(self) -> List[tuple]:
        """Get list of all available actions."""
        return [(a, self.get_action_name(a)) for a in ActionType]
