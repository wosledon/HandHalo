"""System control actions (screenshot, volume, media)."""

import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional
from PIL import ImageGrab
from .base_action import BaseAction, ActionResult


class ScreenshotAction(BaseAction):
    """Take screenshot action."""
    
    def __init__(self, name: str = "screenshot", params: Optional[dict] = None):
        super().__init__(name, params)
        self.save_path = params.get('save_path', '~/Pictures/Screenshots') if params else '~/Pictures/Screenshots'
        self.fullscreen = params.get('fullscreen', True)
        
        # Expand path
        self.save_path = os.path.expanduser(self.save_path)
    
    def execute(self, **kwargs) -> ActionResult:
        """Take screenshot and save."""
        try:
            # Ensure directory exists
            os.makedirs(self.save_path, exist_ok=True)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            filepath = os.path.join(self.save_path, filename)
            
            # Take screenshot
            if self.fullscreen:
                screenshot = ImageGrab.grab()
            else:
                # Could add region selection in future
                screenshot = ImageGrab.grab()
            
            # Save
            screenshot.save(filepath)
            
            return ActionResult(True, f"Screenshot saved to {filepath}", {"path": filepath})
            
        except Exception as e:
            return ActionResult(False, f"Screenshot failed: {e}")


class VolumeAction(BaseAction):
    """Control system volume."""
    
    def __init__(self, name: str = "volume", params: Optional[dict] = None):
        super().__init__(name, params)
        self.action_type = params.get('action', 'up') if params else 'up'
        self.step = params.get('step', 10)
    
    def execute(self, **kwargs) -> ActionResult:
        """Adjust volume."""
        system = platform.system()
        
        try:
            if system == "Windows":
                return self._windows_volume()
            elif system == "Darwin":  # macOS
                return self._macos_volume()
            elif system == "Linux":
                return self._linux_volume()
            else:
                return ActionResult(False, f"Unsupported platform: {system}")
        except Exception as e:
            return ActionResult(False, f"Volume control failed: {e}")
    
    def _windows_volume(self) -> ActionResult:
        """Control Windows volume."""
        try:
            # Try using pycaw if available
            try:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
                
                if self.action_type == 'mute':
                    volume.SetMute(not volume.GetMute(), None)
                    return ActionResult(True, "Toggled mute")
                
                current = volume.GetMasterVolumeLevelScalar()
                
                if self.action_type == 'up':
                    new_vol = min(1.0, current + self.step / 100)
                    volume.SetMasterVolumeLevelScalar(new_vol, None)
                    return ActionResult(True, f"Volume up to {int(new_vol * 100)}%")
                
                elif self.action_type == 'down':
                    new_vol = max(0.0, current - self.step / 100)
                    volume.SetMasterVolumeLevelScalar(new_vol, None)
                    return ActionResult(True, f"Volume down to {int(new_vol * 100)}%")
                
            except ImportError:
                # Fallback to keyboard shortcuts
                import pyautogui
                if self.action_type == 'up':
                    pyautogui.press('volumeup')
                elif self.action_type == 'down':
                    pyautogui.press('volumedown')
                elif self.action_type == 'mute':
                    pyautogui.press('volumemute')
                
                return ActionResult(True, f"Volume {self.action_type} (keyboard)")
                
        except Exception as e:
            return ActionResult(False, f"Windows volume failed: {e}")
    
    def _macos_volume(self) -> ActionResult:
        """Control macOS volume."""
        try:
            if self.action_type == 'up':
                subprocess.run(['osascript', '-e', f'set volume output volume (output volume of (get volume settings) + {self.step})'], check=True)
            elif self.action_type == 'down':
                subprocess.run(['osascript', '-e', f'set volume output volume (output volume of (get volume settings) - {self.step})'], check=True)
            elif self.action_type == 'mute':
                subprocess.run(['osascript', '-e', 'set volume with output muted'], check=True)
            
            return ActionResult(True, f"Volume {self.action_type}")
        except Exception as e:
            return ActionResult(False, f"macOS volume failed: {e}")
    
    def _linux_volume(self) -> ActionResult:
        """Control Linux volume using amixer or pactl."""
        try:
            # Try pactl first
            if self.action_type == 'up':
                subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'+{self.step}%'], check=True)
            elif self.action_type == 'down':
                subprocess.run(['pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'-{self.step}%'], check=True)
            elif self.action_type == 'mute':
                subprocess.run(['pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'], check=True)
            
            return ActionResult(True, f"Volume {self.action_type}")
        except:
            # Fallback to amixer
            try:
                if self.action_type == 'up':
                    subprocess.run(['amixer', 'set', 'Master', f'{self.step}%+'], check=True)
                elif self.action_type == 'down':
                    subprocess.run(['amixer', 'set', 'Master', f'{self.step}%-'], check=True)
                elif self.action_type == 'mute':
                    subprocess.run(['amixer', 'set', 'Master', 'toggle'], check=True)
                
                return ActionResult(True, f"Volume {self.action_type}")
            except Exception as e:
                return ActionResult(False, f"Linux volume failed: {e}")


class MediaAction(BaseAction):
    """Media control actions (play/pause, next, previous)."""
    
    def __init__(self, name: str = "media", params: Optional[dict] = None):
        super().__init__(name, params)
        self.action_type = params.get('action', 'play_pause') if params else 'play_pause'
    
    def execute(self, **kwargs) -> ActionResult:
        """Execute media control."""
        try:
            import pyautogui
            
            key_map = {
                'play_pause': 'playpause',
                'next': 'nexttrack',
                'previous': 'prevtrack',
                'stop': 'stop'
            }
            
            key = key_map.get(self.action_type)
            if not key:
                return ActionResult(False, f"Unknown media action: {self.action_type}")
            
            pyautogui.press(key)
            return ActionResult(True, f"Media {self.action_type}")
            
        except Exception as e:
            return ActionResult(False, f"Media action failed: {e}")


class BrightnessAction(BaseAction):
    """Screen brightness control."""
    
    def __init__(self, name: str = "brightness", params: Optional[dict] = None):
        super().__init__(name, params)
        self.action_type = params.get('action', 'up') if params else 'up'
        self.step = params.get('step', 10)
    
    def execute(self, **kwargs) -> ActionResult:
        """Adjust screen brightness."""
        try:
            import screen_brightness_control as sbc
            
            current = sbc.get_brightness()[0]
            
            if self.action_type == 'up':
                new_brightness = min(100, current + self.step)
                sbc.set_brightness(new_brightness)
                return ActionResult(True, f"Brightness up to {new_brightness}%")
            
            elif self.action_type == 'down':
                new_brightness = max(0, current - self.step)
                sbc.set_brightness(new_brightness)
                return ActionResult(True, f"Brightness down to {new_brightness}%")
            
            else:
                return ActionResult(False, f"Unknown brightness action: {self.action_type}")
                
        except ImportError:
            return ActionResult(False, "screen-brightness-control not installed")
        except Exception as e:
            return ActionResult(False, f"Brightness control failed: {e}")


class SystemLockAction(BaseAction):
    """Lock system screen."""
    
    def __init__(self, name: str = "lock", params: Optional[dict] = None):
        super().__init__(name, params)
    
    def execute(self, **kwargs) -> ActionResult:
        """Lock the screen."""
        system = platform.system()
        
        try:
            if system == "Windows":
                import ctypes
                ctypes.windll.user32.LockWorkStation()
                return ActionResult(True, "Screen locked")
            
            elif system == "Darwin":
                subprocess.run(['/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession', '-suspend'])
                return ActionResult(True, "Screen locked")
            
            elif system == "Linux":
                # Try different locker commands
                lockers = ['gnome-screensaver-command -l', 'xscreensaver-command -lock', 
                          'dm-tool lock', 'loginctl lock-session']
                for locker in lockers:
                    try:
                        subprocess.run(locker.split(), check=True, timeout=2)
                        return ActionResult(True, "Screen locked")
                    except:
                        continue
                return ActionResult(False, "No screen locker found")
            
            else:
                return ActionResult(False, f"Unsupported platform: {system}")
                
        except Exception as e:
            return ActionResult(False, f"Lock failed: {e}")
