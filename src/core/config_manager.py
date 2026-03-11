"""Configuration management for HandHalo."""

import json
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class CameraConfig:
    """Camera settings."""
    device_id: int = 0
    width: int = 640
    height: int = 480
    fps: int = 30


@dataclass
class DetectionConfig:
    """Hand detection settings."""
    confidence_threshold: float = 0.7
    tracking_confidence: float = 0.5
    max_num_hands: int = 2


@dataclass
class MouseControlConfig:
    """Mouse control settings."""
    enabled: bool = True
    mode: str = "index_finger"  # index_finger / palm
    tracking_hand: str = "right"  # right / left / any
    smooth_factor: float = 0.5
    sensitivity: float = 1.5
    dead_zone: float = 0.02
    pinch_threshold: float = 0.08
    click_cooldown: float = 0.3


@dataclass
class VisualizationConfig:
    """Visualization settings."""
    show_camera: bool = True           # Show camera feed
    show_landmarks: bool = True
    show_skeleton: bool = True
    show_connections: bool = True
    show_gesture_name: bool = True
    show_tracking_info: bool = True
    show_gesture_panel: bool = True   # Show gesture control panel
    mirror_camera: bool = True
    window_always_on_top: bool = True


@dataclass
class BindingConfig:
    """Single gesture-action binding."""
    name: str
    enabled: bool = True
    binding_type: str = "gesture"  # gesture / action
    gesture_type: str = "fist"     # for gesture bindings
    action_type_name: str = ""     # for action bindings (grab, release, etc.)
    hand: str = "any"              # right / left / any
    trigger: str = "enter"         # enter / hold / exit
    action_target_type: str = "system"  # system / mouse / keyboard / app
    action: str = "screenshot"
    params: Dict[str, Any] = field(default_factory=dict)
    cooldown: float = 0.5


@dataclass
class AppConfig:
    """Main application configuration."""
    version: str = "1.0"
    camera: CameraConfig = field(default_factory=CameraConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    mouse_control: MouseControlConfig = field(default_factory=MouseControlConfig)
    visualization: VisualizationConfig = field(default_factory=VisualizationConfig)
    bindings: List[BindingConfig] = field(default_factory=list)
    enabled_gestures: List[str] = field(default_factory=list)  # List of enabled gesture names


class ConfigManager:
    """Manage application configuration."""
    
    DEFAULT_CONFIG_PATH = "configs/default.json"
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self.config = AppConfig()
        self._load_default_bindings()
        self._set_default_enabled_gestures()
    
    def _set_default_enabled_gestures(self):
        """Set default enabled gestures."""
        self.config.enabled_gestures = [
            "fist", "open_palm", "pointing", "peace", "pinch",
            "ok", "thumbs_up", "thumbs_down", "rock", "call_me",
            "three_fingers", "spider_man", "pinky_up"
        ]
    
    def _load_default_bindings(self):
        """Load default gesture bindings."""
        self.config.bindings = [
            # Screenshot - GRAB action (open palm -> fist)
            BindingConfig(
                name="截图",
                binding_type="action",
                action_type_name="grab",
                hand="right",
                trigger="enter",
                action_target_type="system",
                action="screenshot",
                params={"save_path": "~/Pictures/Screenshots"},
                cooldown=1.0
            ),
            # Mouse move - Index finger pointing
            BindingConfig(
                name="鼠标移动",
                binding_type="gesture",
                gesture_type="pointing",
                hand="right",
                trigger="hold",
                action_target_type="mouse",
                action="move",
                params={"tracking_point": "index_tip"},
                cooldown=0.0
            ),
            # Mouse click - Pinch
            BindingConfig(
                name="鼠标点击",
                binding_type="gesture",
                gesture_type="pinch",
                hand="right",
                trigger="enter",
                action_target_type="mouse",
                action="click",
                params={"button": "left"},
                cooldown=0.3
            ),
            # Media play/pause - OK
            BindingConfig(
                name="播放/暂停",
                binding_type="gesture",
                gesture_type="ok",
                hand="any",
                trigger="enter",
                action_target_type="system",
                action="media_play_pause",
                cooldown=0.5
            ),
            # Volume up - Thumbs up
            BindingConfig(
                name="音量+",
                binding_type="gesture",
                gesture_type="thumbs_up",
                hand="right",
                trigger="enter",
                action_target_type="system",
                action="volume_up",
                params={"step": 10},
                cooldown=0.3
            ),
            # Volume down - Thumbs down
            BindingConfig(
                name="音量-",
                binding_type="gesture",
                gesture_type="thumbs_down",
                hand="right",
                trigger="enter",
                action_target_type="system",
                action="volume_down",
                params={"step": 10},
                cooldown=0.3
            ),
            # Next track - Rock sign
            BindingConfig(
                name="下一首",
                binding_type="gesture",
                gesture_type="rock",
                hand="right",
                trigger="enter",
                action_target_type="system",
                action="media_next",
                cooldown=0.5
            ),
            # Previous track - Peace sign
            BindingConfig(
                name="上一首",
                binding_type="gesture",
                gesture_type="peace",
                hand="right",
                trigger="enter",
                action_target_type="system",
                action="media_prev",
                cooldown=0.5
            ),
            # Open browser - Call me
            BindingConfig(
                name="打开浏览器",
                binding_type="gesture",
                gesture_type="call_me",
                hand="right",
                trigger="enter",
                action_target_type="app",
                action="launch",
                params={"command": "start chrome"},
                cooldown=2.0
            ),
            # Copy - Three fingers
            BindingConfig(
                name="复制",
                binding_type="gesture",
                gesture_type="three_fingers",
                hand="right",
                trigger="enter",
                action_target_type="keyboard",
                action="hotkey",
                params={"keys": ["ctrl", "c"]},
                cooldown=0.5
            ),
            # Paste - Open palm
            BindingConfig(
                name="粘贴",
                binding_type="gesture",
                gesture_type="open_palm",
                hand="right",
                trigger="enter",
                action_target_type="keyboard",
                action="hotkey",
                params={"keys": ["ctrl", "v"]},
                cooldown=0.5
            ),
        ]
    
    def load(self, path: Optional[str] = None) -> AppConfig:
        """Load configuration from file."""
        path = path or self.config_path
        
        if not os.path.exists(path):
            print(f"Config not found at {path}, using defaults")
            return self.config
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Parse configuration
            self.config = self._parse_config(data)
            self.config_path = path
            print(f"Loaded config from {path}")
            
        except Exception as e:
            print(f"Error loading config: {e}, using defaults")
        
        return self.config
    
    def save(self, path: Optional[str] = None) -> bool:
        """Save configuration to file."""
        path = path or self.config_path
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(path), exist_ok=True)
            
            # Convert to dict
            data = self._config_to_dict(self.config)
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"Saved config to {path}")
            return True
            
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    def _parse_config(self, data: Dict) -> AppConfig:
        """Parse configuration from dictionary."""
        config = AppConfig(version=data.get('version', '1.0'))
        
        # Camera config
        if 'camera' in data:
            cam = data['camera']
            config.camera = CameraConfig(
                device_id=cam.get('device_id', 0),
                width=cam.get('width', 640),
                height=cam.get('height', 480),
                fps=cam.get('fps', 30)
            )
        
        # Detection config
        if 'detection' in data:
            det = data['detection']
            config.detection = DetectionConfig(
                confidence_threshold=det.get('confidence_threshold', 0.7),
                tracking_confidence=det.get('tracking_confidence', 0.5),
                max_num_hands=det.get('max_num_hands', 2)
            )
        
        # Mouse control config
        if 'mouse_control' in data:
            mouse = data['mouse_control']
            config.mouse_control = MouseControlConfig(
                enabled=mouse.get('enabled', True),
                mode=mouse.get('mode', 'index_finger'),
                tracking_hand=mouse.get('tracking_hand', 'right'),
                smooth_factor=mouse.get('smooth_factor', 0.5),
                sensitivity=mouse.get('sensitivity', 1.5),
                dead_zone=mouse.get('dead_zone', 0.02),
                pinch_threshold=mouse.get('pinch_threshold', 0.08),
                click_cooldown=mouse.get('click_cooldown', 0.3)
            )
        
        # Visualization config
        if 'visualization' in data:
            vis = data['visualization']
            config.visualization = VisualizationConfig(
                show_camera=vis.get('show_camera', True),
                show_landmarks=vis.get('show_landmarks', True),
                show_skeleton=vis.get('show_skeleton', True),
                show_connections=vis.get('show_connections', True),
                show_gesture_name=vis.get('show_gesture_name', True),
                show_tracking_info=vis.get('show_tracking_info', True),
                show_gesture_panel=vis.get('show_gesture_panel', True),
                mirror_camera=vis.get('mirror_camera', True),
                window_always_on_top=vis.get('window_always_on_top', True)
            )
        
        # Enabled gestures
        if 'enabled_gestures' in data:
            config.enabled_gestures = data['enabled_gestures']
        
        # Bindings
        if 'bindings' in data:
            config.bindings = []
            for b in data['bindings']:
                config.bindings.append(BindingConfig(
                    name=b.get('name', 'Unnamed'),
                    enabled=b.get('enabled', True),
                    binding_type=b.get('binding_type', 'gesture'),
                    gesture_type=b.get('gesture_type', 'fist'),
                    action_type_name=b.get('action_type_name', ''),
                    hand=b.get('hand', 'any'),
                    trigger=b.get('trigger', 'enter'),
                    action_target_type=b.get('action_target_type', 'system'),
                    action=b.get('action', 'screenshot'),
                    params=b.get('params', {}),
                    cooldown=b.get('cooldown', 0.5)
                ))
        
        return config
    
    def _config_to_dict(self, config: AppConfig) -> Dict:
        """Convert configuration to dictionary."""
        return {
            'version': config.version,
            'camera': {
                'device_id': config.camera.device_id,
                'width': config.camera.width,
                'height': config.camera.height,
                'fps': config.camera.fps
            },
            'detection': {
                'confidence_threshold': config.detection.confidence_threshold,
                'tracking_confidence': config.detection.tracking_confidence,
                'max_num_hands': config.detection.max_num_hands
            },
            'mouse_control': {
                'enabled': config.mouse_control.enabled,
                'mode': config.mouse_control.mode,
                'tracking_hand': config.mouse_control.tracking_hand,
                'smooth_factor': config.mouse_control.smooth_factor,
                'sensitivity': config.mouse_control.sensitivity,
                'dead_zone': config.mouse_control.dead_zone,
                'pinch_threshold': config.mouse_control.pinch_threshold,
                'click_cooldown': config.mouse_control.click_cooldown
            },
            'visualization': {
                'show_camera': config.visualization.show_camera,
                'show_landmarks': config.visualization.show_landmarks,
                'show_skeleton': config.visualization.show_skeleton,
                'show_connections': config.visualization.show_connections,
                'show_gesture_name': config.visualization.show_gesture_name,
                'show_tracking_info': config.visualization.show_tracking_info,
                'show_gesture_panel': config.visualization.show_gesture_panel,
                'mirror_camera': config.visualization.mirror_camera,
                'window_always_on_top': config.visualization.window_always_on_top
            },
            'enabled_gestures': config.enabled_gestures,
            'bindings': [
                {
                    'name': b.name,
                    'enabled': b.enabled,
                    'binding_type': b.binding_type,
                    'gesture_type': b.gesture_type,
                    'action_type_name': b.action_type_name,
                    'hand': b.hand,
                    'trigger': b.trigger,
                    'action_target_type': b.action_target_type,
                    'action': b.action,
                    'params': b.params,
                    'cooldown': b.cooldown
                }
                for b in config.bindings
            ]
        }
    
    def add_binding(self, binding: BindingConfig):
        """Add a new binding."""
        self.config.bindings.append(binding)
    
    def remove_binding(self, name: str) -> bool:
        """Remove a binding by name."""
        for i, b in enumerate(self.config.bindings):
            if b.name == name:
                del self.config.bindings[i]
                return True
        return False
    
    def get_enabled_bindings(self) -> List[BindingConfig]:
        """Get all enabled bindings."""
        return [b for b in self.config.bindings if b.enabled]
    
    def is_gesture_enabled(self, gesture_type: str) -> bool:
        """Check if a gesture is enabled."""
        return gesture_type in self.config.enabled_gestures
    
    def set_gesture_enabled(self, gesture_type: str, enabled: bool):
        """Enable or disable a gesture."""
        if enabled:
            if gesture_type not in self.config.enabled_gestures:
                self.config.enabled_gestures.append(gesture_type)
        else:
            if gesture_type in self.config.enabled_gestures:
                self.config.enabled_gestures.remove(gesture_type)
