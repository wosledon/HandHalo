"""Input simulation - Ultra smooth mouse control."""

import pyautogui
import time
from typing import Optional, Tuple, List
from collections import deque
from .base_action import BaseAction, ActionResult

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.001


class MouseAction(BaseAction):
    """Mouse with multi-stage smoothing."""
    
    def __init__(self, name: str = "mouse", params: Optional[dict] = None):
        super().__init__(name, params)
        self.action_type = params.get('action', 'move') if params else 'move'
        self.button = params.get('button', 'left') if params else 'left'
        
        # History for smoothing
        self.position_history: deque = deque(maxlen=6)
        
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Current display position
        self.display_pos: Optional[Tuple[float, float]] = None
        
        # Target position (where we want to go)
        self.target_pos: Optional[Tuple[float, float]] = None
        
        # Smoothing factor (0-1, lower = more responsive)
        self.smooth_factor = 0.5
        
        # Minimum movement to update
        self.min_movement = 1.0
        
        # Maximum speed (pixels per update)
        self.max_speed = 80.0
        
    def execute(self, **kwargs) -> ActionResult:
        try:
            if self.action_type == 'move':
                return self._do_move(**kwargs)
            elif self.action_type == 'click':
                return self._do_click(**kwargs)
            elif self.action_type == 'drag':
                return self._do_drag(**kwargs)
            else:
                return ActionResult(False, f"Unknown: {self.action_type}")
        except Exception as e:
            return ActionResult(False, f"Error: {e}")
    
    def _do_move(self, **kwargs) -> ActionResult:
        """Ultra-smooth mouse movement."""
        hand_data = kwargs.get('hand_data')
        if not hand_data:
            return ActionResult(False, "No data")
        
        # Get raw position (mirror x for natural feel)
        index_tip = hand_data.index_tip
        raw_x = 1.0 - index_tip.x
        raw_y = index_tip.y
        
        # Add to history
        current_time = time.time()
        self.position_history.append((raw_x, raw_y, current_time))
        
        if len(self.position_history) < 3:
            return ActionResult(True, "Collecting...")
        
        # Stage 1: Simple exponential moving average for responsiveness
        positions = list(self.position_history)
        n = len(positions)
        
        # Linear weights (more weight on recent)
        weights = [i + 1 for i in range(n)]
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
        
        # Weighted average
        target_x = sum(p[0] * w for p, w in zip(positions, weights))
        target_y = sum(p[1] * w for p, w in zip(positions, weights))
        
        # Convert to screen coordinates
        screen_x = target_x * self.screen_width
        screen_y = target_y * self.screen_height
        
        # Stage 2: Smooth interpolation to target
        if self.display_pos is None:
            self.display_pos = (screen_x, screen_y)
            self.target_pos = (screen_x, screen_y)
        
        self.target_pos = (screen_x, screen_y)
        
        # Calculate distance to target
        dx = self.target_pos[0] - self.display_pos[0]
        dy = self.target_pos[1] - self.display_pos[1]
        distance = (dx ** 2 + dy ** 2) ** 0.5
        
        # If very close, don't move (reduce jitter)
        if distance < self.min_movement:
            return ActionResult(True, f"Hold")
        
        # Speed limit for large movements
        if distance > self.max_speed:
            scale = self.max_speed / distance
            dx *= scale
            dy *= scale
        
        # Smooth interpolation
        new_x = self.display_pos[0] + dx * (1 - self.smooth_factor)
        new_y = self.display_pos[1] + dy * (1 - self.smooth_factor)
        
        self.display_pos = (new_x, new_y)
        
        # Clamp to screen
        final_x = int(max(0, min(self.screen_width - 1, new_x)))
        final_y = int(max(0, min(self.screen_height - 1, new_y)))
        
        # Move
        pyautogui.moveTo(final_x, final_y, duration=0)
        
        return ActionResult(True, f"({final_x}, {final_y})")
    
    def _do_click(self, **kwargs) -> ActionResult:
        pyautogui.click(button=self.button)
        return ActionResult(True, "Click")
    
    def _do_drag(self, **kwargs) -> ActionResult:
        hand_data = kwargs.get('hand_data')
        if not hand_data:
            return ActionResult(False, "No data")
        
        index_tip = hand_data.index_tip
        x = int((1.0 - index_tip.x) * self.screen_width)
        y = int(index_tip.y * self.screen_height)
        
        pyautogui.mouseDown(button=self.button)
        pyautogui.moveTo(x, y, duration=0)
        
        return ActionResult(True, f"Drag ({x}, {y})")
    
    def stop_drag(self):
        pyautogui.mouseUp(button=self.button)


class KeyboardAction(BaseAction):
    """Keyboard input."""
    
    def __init__(self, name: str = "keyboard", params: Optional[dict] = None):
        super().__init__(name, params)
        self.action_type = params.get('action', 'press') if params else 'press'
    
    def execute(self, **kwargs) -> ActionResult:
        try:
            if self.action_type == 'press':
                key = self.params.get('key')
                if not key:
                    return ActionResult(False, "No key")
                pyautogui.press(key)
                return ActionResult(True, f"Pressed {key}")
            
            elif self.action_type == 'hotkey':
                keys = self.params.get('keys', [])
                if not keys:
                    return ActionResult(False, "No keys")
                pyautogui.hotkey(*keys)
                return ActionResult(True, f"Hotkey: {'+'.join(keys)}")
            
            elif self.action_type == 'type':
                text = self.params.get('text', '')
                pyautogui.typewrite(text, interval=0.01)
                return ActionResult(True, f"Typed: {text}")
            
            else:
                return ActionResult(False, f"Unknown: {self.action_type}")
                
        except Exception as e:
            return ActionResult(False, f"Error: {e}")
