"""Binding engine that connects gestures/actions to operations."""

import time
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass

from src.core.gesture_recognizer import GestureType, GestureEvent
from src.core.action_recognizer import ActionType, ActionEvent
from src.core.config_manager import BindingConfig
from src.actions.base_action import BaseAction, ActionResult
from src.actions.system_actions import ScreenshotAction, VolumeAction, MediaAction
from src.actions.input_actions import MouseAction, KeyboardAction


@dataclass
class Binding:
    config: BindingConfig
    action: BaseAction
    last_triggered: float = 0.0


class BindingEngine:
    """Engine that manages and executes bindings."""
    
    def __init__(self):
        self.bindings: List[Binding] = []
        self.active_drags: Dict[str, MouseAction] = {}
        self.on_action_result: Optional[Callable[[str, ActionResult], None]] = None
    
    def load_bindings(self, configs: List[BindingConfig]):
        """Load bindings from configuration."""
        self.bindings = []
        
        for config in configs:
            if not config.enabled:
                continue
            
            action = self._create_action(config)
            if action:
                binding = Binding(config=config, action=action)
                self.bindings.append(binding)
        
        print(f"Loaded {len(self.bindings)} bindings")
    
    def _create_action(self, config: BindingConfig) -> Optional[BaseAction]:
        """Create action instance from configuration."""
        try:
            action_type = config.action_target_type
            action_name = config.action
            
            if action_type == 'system':
                if action_name == 'screenshot':
                    return ScreenshotAction(config.name, config.params)
                elif action_name in ['volume_up', 'volume_down', 'volume_mute']:
                    params = config.params.copy()
                    params['action'] = action_name.replace('volume_', '')
                    return VolumeAction(config.name, params)
                elif action_name in ['media_play_pause', 'media_next', 'media_prev']:
                    params = config.params.copy()
                    params['action'] = action_name.replace('media_', '')
                    return MediaAction(config.name, params)
            
            elif action_type == 'mouse':
                params = config.params.copy()
                params['action'] = action_name
                return MouseAction(config.name, params)
            
            elif action_type == 'keyboard':
                params = config.params.copy()
                params['action'] = action_name
                return KeyboardAction(config.name, params)
            
            return None
            
        except Exception as e:
            print(f"Failed to create action {config.name}: {e}")
            return None
    
    def handle_gesture(self, event: GestureEvent):
        """Handle a gesture event."""
        current_time = time.time()
        gesture_name = event.gesture.name.lower()
        hand = event.hand.handedness.lower()
        
        for binding in self.bindings:
            config = binding.config
            
            if config.binding_type != 'gesture':
                continue
            
            if config.gesture_type != gesture_name:
                continue
            if config.hand != 'any' and config.hand != hand:
                continue
            if config.trigger != event.trigger_type:
                continue
            if not binding.action.can_execute(current_time):
                continue
            
            self._execute(binding, event, current_time)
    
    def handle_action(self, event: ActionEvent):
        """Handle an action event."""
        current_time = time.time()
        action_name = event.action.name.lower()
        hand = event.hand_id.split('_')[0].lower()
        
        for binding in self.bindings:
            config = binding.config
            
            if config.binding_type != 'action':
                continue
            
            if config.action_type_name != action_name:
                continue
            if config.hand != 'any' and config.hand != hand:
                continue
            if not binding.action.can_execute(current_time):
                continue
            
            self._execute(binding, event, current_time)
    
    def _execute(self, binding: Binding, event, current_time: float):
        """Execute a binding's action."""
        config = binding.config
        
        # Pass hand_data for mouse movement
        if hasattr(event, 'hand'):
            result = binding.action.execute(hand_data=event.hand, gesture_event=event)
        else:
            result = binding.action.execute(action_event=event)
        
        binding.action.update_execution_time(current_time)
        binding.last_triggered = current_time
        
        if self.on_action_result:
            self.on_action_result(config.name, result)
        
        status = "[OK]" if result.success else "[FAIL]"
        trigger = config.action_type_name if config.binding_type == 'action' else config.gesture_type
        print(f"{status} {config.name} ({trigger}): {result.message}")
    
    def update_continuous_actions(self, event: GestureEvent):
        """Update continuous actions (mouse movement)."""
        gesture_name = event.gesture.name.lower()
        hand = event.hand.handedness.lower()
        
        for binding in self.bindings:
            config = binding.config
            
            if config.binding_type != 'gesture':
                continue
            if config.trigger != 'hold':
                continue
            if config.gesture_type != gesture_name:
                continue
            if config.hand != 'any' and config.hand != hand:
                continue
            
            result = binding.action.execute(hand_data=event.hand, gesture_event=event)
            
            if self.on_action_result:
                self.on_action_result(config.name, result)
    
    def get_binding_status(self) -> List[dict]:
        """Get status of all bindings."""
        current_time = time.time()
        status = []
        
        for binding in self.bindings:
            config = binding.config
            cooldown = max(0, config.cooldown - (current_time - binding.last_triggered))
            trigger = config.action_type_name if config.binding_type == 'action' else config.gesture_type
            
            status.append({
                'name': config.name,
                'enabled': config.enabled,
                'type': config.binding_type,
                'trigger': trigger,
                'action': f"{config.action_target_type}.{config.action}",
                'cooldown_remaining': cooldown,
            })
        
        return status
