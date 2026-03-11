"""Command-line demo of HandHalo gesture recognition.

This demo runs without GUI and prints detected gestures to console.
Press 'q' in the terminal or Ctrl+C to exit.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import time
from src.core.detector import HandDetector
from src.core.gesture_recognizer import GestureRecognizer, GestureEvent, GestureType
from src.core.config_manager import ConfigManager
from src.bindings.binding_engine import BindingEngine


def print_gesture_help():
    """Print available gestures help."""
    print("\n" + "=" * 60)
    print("Available Gestures:")
    print("=" * 60)
    
    gestures = [
        ("FIST", "拳头", "所有手指弯曲握拳"),
        ("OPEN_PALM", "张开", "所有手指伸直张开"),
        ("POINTING", "指向", "仅食指伸直"),
        ("PEACE", "剪刀手", "食指+中指伸直"),
        ("PINCH", "捏合", "拇指+食指靠近"),
        ("OK", "OK", "拇指食指成圈，其他伸直"),
        ("THUMBS_UP", "点赞", "拇指向上，其他握拳"),
        ("THUMBS_DOWN", "差评", "拇指向下，其他握拳"),
        ("ROCK", "摇滚", "食指+小指伸直"),
        ("CALL_ME", "打电话", "拇指+小指伸直"),
        ("THREE_FINGERS", "三指", "食指+中指+无名指伸直"),
        ("SPIDER_MAN", "蜘蛛侠", "拇指+食指+小指伸直"),
        ("PINKY_UP", "小指", "仅小指伸直"),
    ]
    
    for code, name, desc in gestures:
        print(f"  {code:15} {name:10} - {desc}")
    
    print("\n" + "=" * 60)
    print("Default Bindings:")
    print("=" * 60)
    
    bindings = [
        ("拳头", "截图"),
        ("指向", "鼠标移动"),
        ("捏合", "鼠标点击"),
        ("OK", "播放/暂停"),
        ("点赞", "音量+"),
        ("差评", "音量-"),
        ("摇滚", "下一首"),
        ("剪刀手", "上一首"),
        ("三指", "复制"),
        ("张开", "粘贴"),
    ]
    
    for gesture, action in bindings:
        print(f"  {gesture:10} -> {action}")
    
    print("\n" + "=" * 60)


def main():
    """Run CLI demo."""
    print("=" * 60)
    print("HandHalo - Gesture Recognition Demo (CLI Mode)")
    print("=" * 60)
    
    print_gesture_help()
    
    print("\nControls:")
    print("  - Show camera feed in window (if available)")
    print("  - Detect gestures and print to console")
    print("  - Press 'q' in window or Ctrl+C to exit")
    print()
    
    # Load config
    config_manager = ConfigManager()
    config = config_manager.load()
    
    # Initialize components
    print("Initializing...")
    detector = HandDetector(
        max_num_hands=config.detection.max_num_hands,
        min_detection_confidence=config.detection.confidence_threshold,
        min_tracking_confidence=config.detection.tracking_confidence
    )
    recognizer = GestureRecognizer()
    
    # Setup enabled gestures from config
    enabled = config.enabled_gestures
    gesture_map = {g.name.lower(): g for g in GestureType}
    enabled_types = [gesture_map[g] for g in enabled if g in gesture_map]
    recognizer.set_enabled_gestures(enabled_types)
    
    print(f"Enabled gestures: {len(enabled_types)}")
    
    # Setup binding engine
    engine = BindingEngine()
    engine.load_bindings(config_manager.get_enabled_bindings())
    
    # Track gesture events
    last_gesture_time = {}
    
    def on_gesture(event: GestureEvent):
        gesture_name = recognizer.get_gesture_name(event.gesture)
        hand = event.hand.handedness
        trigger = event.trigger_type
        
        # Throttle output for hold events
        current_time = time.time()
        if event.trigger_type == 'hold':
            key = f"{hand}_{event.gesture.name}"
            if key in last_gesture_time:
                if current_time - last_gesture_time[key] < 0.5:  # Only print every 0.5s
                    # Still handle the action
                    engine.handle_gesture(event)
                    engine.update_continuous_actions(event)
                    return
            last_gesture_time[key] = current_time
        
        # Print gesture info
        trigger_icons = {
            'enter': '>>>',
            'hold': '===',
            'exit': '<<<'
        }
        icon = trigger_icons.get(trigger, '---')
        
        print(f"{icon} [{hand:5}] {gesture_name:10} ({trigger})")
        
        # Handle the gesture
        engine.handle_gesture(event)
        
        # Handle continuous actions for hold
        if event.trigger_type == 'hold':
            engine.update_continuous_actions(event)
    
    recognizer.on_gesture_enter = on_gesture
    recognizer.on_gesture_hold = on_gesture
    recognizer.on_gesture_exit = on_gesture
    
    # Open camera
    print(f"Opening camera {config.camera.device_id}...")
    cap = cv2.VideoCapture(config.camera.device_id)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.camera.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.camera.height)
    
    if not cap.isOpened():
        print("Failed to open camera!")
        return 1
    
    print("Camera opened successfully!")
    print()
    print("Starting gesture detection...")
    print("-" * 60)
    
    # Try to create window (may fail in headless environment)
    window_created = False
    try:
        cv2.namedWindow("HandHalo - Press 'q' to exit", cv2.WINDOW_NORMAL)
        window_created = True
    except:
        print("Note: Cannot create window (running in headless mode)")
        print("Gestures will still be detected and printed to console")
    
    fps_time = time.time()
    frame_count = 0
    fps = 0.0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Detect hands
            hands_data = detector.detect(frame)
            
            # Recognize gestures
            for i, hand_data in enumerate(hands_data):
                hand_id = f"{hand_data.handedness}_{i}"
                recognizer.recognize(hand_data, hand_id)
            
            # Calculate FPS
            frame_count += 1
            if frame_count % 30 == 0:
                current_time = time.time()
                fps = 30 / (current_time - fps_time)
                fps_time = current_time
            
            # Draw landmarks
            if window_created:
                display_frame = detector.draw_landmarks(
                    frame, hands_data,
                    show_skeleton=True,
                    show_connections=True,
                    show_gesture_name=True,
                    mirror=True
                )
                
                # Add FPS
                cv2.putText(
                    display_frame, f"FPS: {fps:.1f}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2
                )
                
                # Add enabled gesture count
                cv2.putText(
                    display_frame, f"Gestures: {len(enabled_types)}",
                    (10, 60), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2
                )
                
                # Show frame
                cv2.imshow("HandHalo - Press 'q' to exit", display_frame)
                
                # Check for quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print()
                    print("'q' pressed, exiting...")
                    break
    
    except KeyboardInterrupt:
        print()
        print("Ctrl+C pressed, exiting...")
    
    finally:
        # Cleanup
        cap.release()
        detector.release()
        if window_created:
            cv2.destroyAllWindows()
        
        print()
        print("-" * 60)
        print("Demo finished!")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
