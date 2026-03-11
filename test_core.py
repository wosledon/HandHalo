"""Test core functionality without GUI."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
from src.core.detector import HandDetector
from src.core.gesture_recognizer import GestureRecognizer, GestureType
from src.core.config_manager import ConfigManager
from src.bindings.binding_engine import BindingEngine
from src.utils.camera import CameraManager


def test_camera():
    """Test camera access."""
    print("=" * 50)
    print("Testing Camera")
    print("=" * 50)
    
    cameras = CameraManager.list_cameras()
    print(f"Found {len(cameras)} cameras:")
    for cam_id, cam_name in cameras:
        print(f"  [{cam_id}] {cam_name}")
    
    if not cameras:
        print("No cameras found, skipping camera test")
        return False
    
    # Test first camera
    cam_id = cameras[0][0]
    print(f"\nTesting camera {cam_id}...")
    
    if CameraManager.test_camera(cam_id):
        print("[OK] Camera test passed")
        return True
    else:
        print("[FAIL] Camera test failed")
        return False


def test_hand_detection():
    """Test hand detection with sample image."""
    print("\n" + "=" * 50)
    print("Testing Hand Detection")
    print("=" * 50)
    
    detector = HandDetector()
    
    # Create a blank image
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Detect (should return empty list for blank image)
    hands = detector.detect(frame)
    print(f"[OK] Detector initialized (found {len(hands)} hands on blank image)")
    
    detector.release()
    return True


def test_gesture_recognizer():
    """Test gesture recognition."""
    print("\n" + "=" * 50)
    print("Testing Gesture Recognizer")
    print("=" * 50)
    
    recognizer = GestureRecognizer()
    
    # Test gesture names
    gestures = [
        GestureType.FIST,
        GestureType.OPEN_PALM,
        GestureType.POINTING,
        GestureType.OK,
        GestureType.THUMBS_UP,
        GestureType.THUMBS_DOWN,
        GestureType.PINCH,
        GestureType.PEACE,
    ]
    
    print("Supported gestures:")
    for g in gestures:
        name = recognizer.get_gesture_name(g)
        print(f"  - {g.name}: {name}")
    
    print("\n[OK] Gesture recognizer initialized")
    return True


def test_config_manager():
    """Test configuration management."""
    print("\n" + "=" * 50)
    print("Testing Config Manager")
    print("=" * 50)
    
    config_manager = ConfigManager()
    config = config_manager.load()
    
    print(f"Version: {config.version}")
    print(f"Camera: {config.camera.device_id} ({config.camera.width}x{config.camera.height})")
    print(f"Detection confidence: {config.detection.confidence_threshold}")
    print(f"Mouse control: {'enabled' if config.mouse_control.enabled else 'disabled'}")
    print(f"\nBindings ({len(config.bindings)} total):")
    
    for b in config.bindings:
        status = "[ON]" if b.enabled else "[OFF]"
        print(f"  {status} {b.name}: {b.gesture_type} -> {b.action_type}.{b.action}")
    
    # Test save
    config_manager.save()
    print("\n[OK] Config saved successfully")
    
    return True


def test_binding_engine():
    """Test binding engine."""
    print("\n" + "=" * 50)
    print("Testing Binding Engine")
    print("=" * 50)
    
    config_manager = ConfigManager()
    config_manager.load()
    
    engine = BindingEngine()
    engine.load_bindings(config_manager.get_enabled_bindings())
    
    print(f"[OK] Loaded {len(engine.bindings)} bindings")
    
    # Show binding status
    status = engine.get_binding_status()
    for s in status:
        print(f"  - {s['name']}: {s['gesture']} -> {s['action']}")
    
    return True


def test_actions():
    """Test action classes."""
    print("\n" + "=" * 50)
    print("Testing Action Classes")
    print("=" * 50)
    
    from src.actions.system_actions import ScreenshotAction, MediaAction
    from src.actions.input_actions import MouseAction
    
    # Test screenshot action (without actually taking screenshot)
    screenshot = ScreenshotAction("test_screenshot", {"save_path": "./test_screenshots"})
    print(f"[OK] Screenshot action created: {screenshot.name}")
    
    # Test media action
    media = MediaAction("test_media", {"action": "play_pause"})
    print(f"[OK] Media action created: {media.name}")
    
    # Test mouse action
    mouse = MouseAction("test_mouse", {"action": "move"})
    print(f"[OK] Mouse action created: {mouse.name}")
    
    return True


def main():
    """Run all tests."""
    print("\n" + "=" * 50)
    print("HandHalo Core Functionality Test")
    print("=" * 50)
    
    tests = [
        ("Config Manager", test_config_manager),
        ("Hand Detection", test_hand_detection),
        ("Gesture Recognizer", test_gesture_recognizer),
        ("Binding Engine", test_binding_engine),
        ("Action Classes", test_actions),
        ("Camera", test_camera),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n[FAIL] {name} test failed: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Summary")
    print("=" * 50)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status}: {name}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n[SUCCESS] All tests passed!")
    else:
        print(f"\n[WARNING] {total - passed} test(s) failed")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
