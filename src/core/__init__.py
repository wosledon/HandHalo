"""Core module for HandHalo gesture recognition."""

from .detector import HandDetector
from .gesture_recognizer import GestureRecognizer
from .config_manager import ConfigManager

__all__ = ['HandDetector', 'GestureRecognizer', 'ConfigManager']
