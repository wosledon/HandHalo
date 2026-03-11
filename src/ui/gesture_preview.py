"""Gesture preview window with optimized layout."""

import sys
import cv2
import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, 
    QPushButton, QCheckBox, QFrame, QSplitter, QGroupBox, QGridLayout
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QImage, QPixmap, QFont

from src.core.detector import HandDetector, HandData
from src.core.gesture_recognizer import GestureRecognizer, GestureEvent, GestureType
from src.core.action_recognizer import ActionRecognizer, ActionEvent, ActionType


class CameraThread(QThread):
    """Thread for camera capture and processing."""
    
    # Send both raw frame and hands data for flexible display
    frame_ready = pyqtSignal(np.ndarray, np.ndarray, list)  # raw_frame, skeleton_frame, hands_data
    gesture_detected = pyqtSignal(object)
    action_detected = pyqtSignal(object)
    fps_updated = pyqtSignal(float)
    
    def __init__(self, detector: HandDetector, recognizer: GestureRecognizer,
                 action_recognizer: ActionRecognizer,
                 camera_id: int = 0, width: int = 640, height: int = 480):
        super().__init__()
        self.detector = detector
        self.recognizer = recognizer
        self.action_recognizer = action_recognizer
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.running = False
        self.mirror = False
        
    def run(self):
        cap = cv2.VideoCapture(self.camera_id)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
        if not cap.isOpened():
            print(f"Failed to open camera {self.camera_id}")
            return
        
        self.running = True
        frame_count = 0
        fps = 0.0
        fps_time = cv2.getTickCount()
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Store raw frame copy
            raw_frame = frame.copy()
            
            hands_data = self.detector.detect(frame)
            
            for i, hand_data in enumerate(hands_data):
                hand_id = f"{hand_data.handedness}_{i}"
                event = self.recognizer.recognize(hand_data, hand_id)
                if event:
                    self.gesture_detected.emit(event)
                    action_event = self.action_recognizer.update(event, hand_id)
                    if action_event:
                        self.action_detected.emit(action_event)
            
            frame_count += 1
            if frame_count % 30 == 0:
                current_time = cv2.getTickCount()
                fps = 30 / ((current_time - fps_time) / cv2.getTickFrequency())
                fps_time = current_time
                self.fps_updated.emit(fps)
            
            # Create skeleton-only frame (on black background)
            black_bg = np.zeros_like(frame)
            skeleton_frame = self.detector.draw_landmarks(
                black_bg, hands_data,
                show_skeleton=True,
                show_connections=True,
                show_gesture_name=True,
                mirror=self.mirror
            )
            
            # Add FPS and hand count to skeleton frame
            cv2.putText(skeleton_frame, f"FPS: {fps:.1f}",
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(skeleton_frame, f"Hands: {len(hands_data)}",
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Send raw frame and skeleton frame
            self.frame_ready.emit(raw_frame, skeleton_frame, hands_data)
        
        cap.release()
    
    def stop(self):
        self.running = False
        self.wait()


class ControlPanel(QWidget):
    """Compact control panel."""
    
    gesture_toggled = pyqtSignal(str, bool)
    
    def __init__(self, recognizer: GestureRecognizer, action_recognizer: ActionRecognizer, parent=None):
        super().__init__(parent)
        self.recognizer = recognizer
        self.action_recognizer = action_recognizer
        self.checkboxes = {}
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Title
        title = QLabel("HandHalo 控制面板")
        title.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #007acc;")
        layout.addWidget(title)
        
        # Gestures section
        gesture_group = QGroupBox("手势开关")
        gesture_group.setStyleSheet("""
            QGroupBox { color: #ccc; border: 1px solid #444; border-radius: 5px; margin-top: 10px; padding-top: 10px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
        """)
        gesture_layout = QGridLayout(gesture_group)
        
        gestures = self.recognizer.get_all_gestures()
        row, col = 0, 0
        for gesture, name in gestures:
            cb = QCheckBox(f"{name}")
            cb.setChecked(True)
            cb.setStyleSheet("color: #ddd;")
            self.checkboxes[gesture.name.lower()] = cb
            cb.toggled.connect(lambda checked, gt=gesture.name.lower(): self.gesture_toggled.emit(gt, checked))
            gesture_layout.addWidget(cb, row, col)
            col += 1
            if col > 1:
                col = 0
                row += 1
        
        layout.addWidget(gesture_group)
        
        # Actions section
        action_group = QGroupBox("动作说明")
        action_group.setStyleSheet("""
            QGroupBox { color: #00cc7a; border: 1px solid #444; border-radius: 5px; margin-top: 10px; padding-top: 10px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
        """)
        action_layout = QVBoxLayout(action_group)
        
        actions = [
            ("抓握 (GRAB)", "张开手掌 → 握拳", "截图"),
            ("释放 (RELEASE)", "握拳 → 张开手掌", "无"),
            ("点击 (CLICK)", "快速捏合", "鼠标点击"),
        ]
        
        for name, seq, bind in actions:
            lbl = QLabel(f"<b>{name}</b><br/><span style='color:#888'>{seq}</span><br/><span style='color:#0a0'>绑定: {bind}</span>")
            lbl.setStyleSheet("color: #ccc; padding: 5px;")
            action_layout.addWidget(lbl)
        
        layout.addWidget(action_group)
        layout.addStretch()
        
        self.setStyleSheet("background-color: #2a2a2a;")
        self.setMinimumWidth(250)
        self.setMaximumWidth(300)


class GesturePreviewWindow(QWidget):
    """Optimized gesture preview window."""
    
    gesture_event = pyqtSignal(object)
    action_event = pyqtSignal(object)
    
    def __init__(self, detector: HandDetector, recognizer: GestureRecognizer,
                 action_recognizer: ActionRecognizer, config=None, parent=None):
        super().__init__(parent)
        
        self.detector = detector
        self.recognizer = recognizer
        self.action_recognizer = action_recognizer
        self.config = config
        
        self.setWindowTitle("HandHalo")
        self.setMinimumSize(700, 520)
        
        self.camera_id = 0
        self.camera_width = 640
        self.camera_height = 480
        self.show_camera = True
        self.mirror = False  # Default to OFF
        
        if config:
            self.camera_id = config.camera.device_id
            self.camera_width = config.camera.width
            self.camera_height = config.camera.height
            self.show_camera = config.visualization.show_camera
            self.mirror = getattr(config.visualization, 'mirror_camera', False)
        
        self._setup_ui()
        self._setup_camera()
    
    def _setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left: Display area
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(5)
        left_layout.setContentsMargins(5, 5, 5, 5)
        
        # Single display label
        self.display_label = QLabel()
        self.display_label.setFixedSize(640, 480)
        self.display_label.setStyleSheet("background-color: #0a0a0a;")
        self.display_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self.display_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Info bar
        info_layout = QHBoxLayout()
        
        self.fps_label = QLabel("FPS: --")
        self.fps_label.setFont(QFont("Consolas", 9))
        info_layout.addWidget(self.fps_label)
        
        info_layout.addStretch()
        
        self.gesture_label = QLabel("手势: --")
        self.gesture_label.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self.gesture_label.setStyleSheet("color: #00ff00;")
        info_layout.addWidget(self.gesture_label)
        
        info_layout.addStretch()
        
        self.action_label = QLabel("动作: --")
        self.action_label.setFont(QFont("Microsoft YaHei", 10))
        self.action_label.setStyleSheet("color: #00cc7a;")
        info_layout.addWidget(self.action_label)
        
        left_layout.addLayout(info_layout)
        
        # Controls
        controls = QFrame()
        controls.setStyleSheet("background-color: #2a2a2a; border-radius: 5px;")
        ctrl_layout = QHBoxLayout(controls)
        ctrl_layout.setSpacing(10)
        
        self.camera_cb = QCheckBox("显示摄像头")
        self.camera_cb.setChecked(self.show_camera)
        self.camera_cb.setStyleSheet("color: #ccc;")
        self.camera_cb.toggled.connect(self._toggle_camera)
        ctrl_layout.addWidget(self.camera_cb)
        
        self.mirror_cb = QCheckBox("镜像")
        self.mirror_cb.setChecked(self.mirror)
        self.mirror_cb.setStyleSheet("color: #ccc;")
        self.mirror_cb.toggled.connect(self._toggle_mirror)
        ctrl_layout.addWidget(self.mirror_cb)
        
        self.panel_cb = QCheckBox("显示面板")
        self.panel_cb.setChecked(True)
        self.panel_cb.setStyleSheet("color: #ccc;")
        self.panel_cb.toggled.connect(self._toggle_panel)
        ctrl_layout.addWidget(self.panel_cb)
        
        ctrl_layout.addStretch()
        
        self.top_btn = QPushButton("置顶")
        self.top_btn.setCheckable(True)
        self.top_btn.setChecked(True)
        self.top_btn.setStyleSheet("""
            QPushButton { background-color: #3a3a3a; color: white; border: none; padding: 5px 15px; border-radius: 3px; }
            QPushButton:checked { background-color: #007acc; }
        """)
        self.top_btn.clicked.connect(self._toggle_topmost)
        ctrl_layout.addWidget(self.top_btn)
        
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.setCheckable(True)
        self.pause_btn.setStyleSheet("""
            QPushButton { background-color: #3a3a3a; color: white; border: none; padding: 5px 15px; border-radius: 3px; }
            QPushButton:checked { background-color: #cc7a00; }
        """)
        ctrl_layout.addWidget(self.pause_btn)
        
        left_layout.addWidget(controls)
        
        splitter.addWidget(left_panel)
        
        # Right: Control panel
        self.control_panel = ControlPanel(self.recognizer, self.action_recognizer)
        self.control_panel.gesture_toggled.connect(self._on_gesture_toggled)
        splitter.addWidget(self.control_panel)
        
        splitter.setSizes([650, 250])
        main_layout.addWidget(splitter)
        
        self.setStyleSheet("background-color: #1e1e1e;")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint)
    
    def _setup_camera(self):
        self.camera_thread = CameraThread(
            self.detector, self.recognizer, self.action_recognizer,
            self.camera_id, self.camera_width, self.camera_height
        )
        self.camera_thread.frame_ready.connect(self._update_frame)
        self.camera_thread.gesture_detected.connect(self._on_gesture)
        self.camera_thread.action_detected.connect(self._on_action)
        self.camera_thread.fps_updated.connect(self._update_fps)
    
    def _update_frame(self, raw_frame: np.ndarray, skeleton_frame: np.ndarray, hands_data: list):
        if self.pause_btn.isChecked():
            return
        
        # Check current state of checkbox
        show_cam = self.camera_cb.isChecked()
        
        if show_cam:
            # Show camera with skeleton overlay
            # Draw skeleton on raw frame
            display_frame = self.detector.draw_landmarks(
                raw_frame.copy(), hands_data,
                show_skeleton=True,
                show_connections=True,
                show_gesture_name=True,
                mirror=self.mirror
            )
            # Add FPS
            h, w = display_frame.shape[:2]
            cv2.putText(display_frame, f"FPS: {self.fps_label.text().replace('FPS: ', '')}",
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(display_frame, f"Hands: {len(hands_data)}",
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            frame_to_show = display_frame
        else:
            # Show only skeleton on white background
            h, w = skeleton_frame.shape[:2]
            # Create white background
            white_bg = np.ones((h, w, 3), dtype=np.uint8) * 255
            
            # Copy non-black pixels from skeleton frame to white background
            gray = cv2.cvtColor(skeleton_frame, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray, 10, 255, cv2.THRESH_BINARY)
            mask_3ch = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            
            skeleton_pixels = cv2.bitwise_and(skeleton_frame, mask_3ch)
            white_bg = cv2.bitwise_and(white_bg, cv2.bitwise_not(mask_3ch))
            frame_to_show = cv2.add(white_bg, skeleton_pixels)
        
        # Convert to QPixmap
        h, w, ch = frame_to_show.shape
        rgb_frame = cv2.cvtColor(frame_to_show, cv2.COLOR_BGR2RGB)
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        # Scale to fit
        scaled = pixmap.scaled(self.display_label.size(), Qt.AspectRatioMode.KeepAspectRatio, 
                              Qt.TransformationMode.SmoothTransformation)
        self.display_label.setPixmap(scaled)
    
    def _on_gesture(self, event: GestureEvent):
        gesture_name = self.recognizer.get_gesture_name(event.gesture)
        triggers = {'enter': '开始', 'hold': '保持', 'exit': '结束'}
        
        if event.position:
            pos_str = f"({event.position[0]:.2f}, {event.position[1]:.2f})"
        else:
            pos_str = ""
        
        self.gesture_label.setText(f"{gesture_name} [{triggers.get(event.trigger_type, '')}] {pos_str}")
        self.gesture_event.emit(event)
    
    def _on_action(self, event: ActionEvent):
        action_name = self.action_recognizer.get_action_name(event.action)
        conf = int(event.confidence * 100)
        self.action_label.setText(f"{action_name} ({conf}%)")
        self.action_event.emit(event)
    
    def _update_fps(self, fps: float):
        self.fps_label.setText(f"FPS: {fps:.1f}")
    
    def _toggle_camera(self, checked: bool):
        self.show_camera = checked
    
    def _toggle_mirror(self, checked: bool):
        self.mirror = checked
        if self.camera_thread:
            self.camera_thread.mirror = checked
    
    def _toggle_panel(self, checked: bool):
        self.control_panel.setVisible(checked)
    
    def _toggle_topmost(self, checked: bool):
        flags = self.windowFlags()
        if checked:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()
    
    def _on_gesture_toggled(self, gesture_type: str, enabled: bool):
        gesture_map = {g.name.lower(): g for g in GestureType}
        if gesture_type in gesture_map:
            self.recognizer.enable_gesture(gesture_map[gesture_type], enabled)
    
    def start(self):
        self.camera_thread.start()
    
    def stop(self):
        self.camera_thread.stop()
    
    def closeEvent(self, event):
        self.stop()
        event.accept()
