"""System tray application for HandHalo."""

import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QWidget, 
    QMessageBox, QDialog, QVBoxLayout, QLabel, 
    QPushButton, QTextEdit, QHBoxLayout
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QAction, QFont

from src.core.detector import HandDetector
from src.core.gesture_recognizer import GestureRecognizer
from src.core.action_recognizer import ActionRecognizer, ActionType
from src.core.config_manager import ConfigManager
from src.bindings.binding_engine import BindingEngine
from src.ui.gesture_preview import GesturePreviewWindow


class HandHaloWorker(QThread):
    """Background worker for gesture recognition."""
    
    gesture_detected = pyqtSignal(object)
    action_result = pyqtSignal(str, object)  # binding_name, result
    status_changed = pyqtSignal(str)
    
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config_manager = config_manager
        self.running = False
        
        # Initialize components
        config = config_manager.config
        self.detector = HandDetector(
            max_num_hands=config.detection.max_num_hands,
            min_detection_confidence=config.detection.confidence_threshold,
            min_tracking_confidence=config.detection.tracking_confidence
        )
        self.recognizer = GestureRecognizer()
        self.action_recognizer = ActionRecognizer()
        self.binding_engine = BindingEngine()
        
        # Setup enabled gestures from config
        self._setup_enabled_gestures()
        
        # Setup bindings
        self.binding_engine.load_bindings(config_manager.get_enabled_bindings())
        self.binding_engine.on_action_result = self._on_action_result
        
        # Connect gesture events
        self.recognizer.on_gesture_enter = self._on_gesture
        self.recognizer.on_gesture_hold = self._on_gesture
        self.recognizer.on_gesture_exit = self._on_gesture
        
        # Connect action recognition
        self.action_recognizer.on_action = self._on_action
        
        # Camera settings
        self.camera_id = config.camera.device_id
        self.camera_width = config.camera.width
        self.camera_height = config.camera.height
    
    def _setup_enabled_gestures(self):
        """Setup enabled gestures from config."""
        from src.core.gesture_recognizer import GestureType
        
        enabled = self.config_manager.config.enabled_gestures
        gesture_map = {g.name.lower(): g for g in GestureType}
        
        enabled_types = []
        for gesture_name in enabled:
            if gesture_name in gesture_map:
                enabled_types.append(gesture_map[gesture_name])
        
        self.recognizer.set_enabled_gestures(enabled_types)
    
    def _on_gesture(self, event):
        """Handle gesture event."""
        self.gesture_detected.emit(event)
        self.binding_engine.handle_gesture(event)
        
        # Process for action recognition
        hand_id = f"{event.hand.handedness}_0"
        action_event = self.action_recognizer.update(event, hand_id)
        if action_event:
            self._on_action(action_event)
        
        # Handle continuous actions for hold events
        if event.trigger_type == 'hold':
            self.binding_engine.update_continuous_actions(event)
    
    def _on_action(self, event):
        """Handle action event."""
        self.binding_engine.handle_action(event)
    
    def _on_action_result(self, name, result):
        """Handle action result."""
        self.action_result.emit(name, result)
    
    def run(self):
        """Main processing loop."""
        import cv2
        
        cap = cv2.VideoCapture(self.camera_id)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera_height)
        
        if not cap.isOpened():
            self.status_changed.emit("相机打开失败")
            return
        
        self.running = True
        self.status_changed.emit("运行中")
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Detect hands
            hands_data = self.detector.detect(frame)
            
            # Recognize gestures
            for i, hand_data in enumerate(hands_data):
                hand_id = f"{hand_data.handedness}_{i}"
                self.recognizer.recognize(hand_data, hand_id)
        
        cap.release()
        self.status_changed.emit("已停止")
    
    def stop(self):
        """Stop the worker."""
        self.running = False
        self.wait()


class AboutDialog(QDialog):
    """About dialog."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于 HandHalo")
        self.setFixedSize(400, 300)
        
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("HandHalo")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #007acc;")
        layout.addWidget(title)
        
        # Version
        version = QLabel("版本 1.0")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        
        # Description
        desc = QLabel("手势识别绑定控制系统\n\n通过摄像头识别手势，绑定各种操作\n如截图、音量控制、鼠标控制等")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        # Gestures info
        gestures = QTextEdit()
        gestures.setReadOnly(True)
        gestures.setText("""支持的手势：
• 拳头 - 截图
• 食指伸直 - 鼠标移动
• 捏合 - 鼠标点击
• OK - 播放/暂停
• 点赞 - 音量+
• 差评 - 音量-
• 张开手掌 - 滚动""")
        layout.addWidget(gestures)
        
        # OK button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)


class TrayApplication:
    """System tray application."""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        
        # Load configuration
        self.config_manager = ConfigManager()
        self.config_manager.load()
        
        # Create tray icon
        self.tray_icon = QSystemTrayIcon()
        self._create_icon()
        
        # Create menu
        self.menu = QMenu()
        self._create_menu()
        
        self.tray_icon.setContextMenu(self.menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        
        # Worker thread
        self.worker = HandHaloWorker(self.config_manager)
        self.worker.status_changed.connect(self._on_status_changed)
        self.worker.action_result.connect(self._on_action_result)
        
        # Preview window
        self.preview_window = None
        
        # Status
        self.is_running = False
    
    def _create_icon(self):
        """Create tray icon."""
        # Create a simple icon using Qt
        from PyQt6.QtGui import QPixmap, QPainter, QColor, QBrush
        
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw hand shape (simplified)
        painter.setBrush(QBrush(QColor(0, 122, 204)))
        painter.setPen(Qt.PenStyle.NoPen)
        
        # Palm
        painter.drawEllipse(20, 30, 24, 28)
        # Fingers
        painter.drawRoundedRect(22, 10, 6, 25, 3, 3)
        painter.drawRoundedRect(30, 8, 6, 27, 3, 3)
        painter.drawRoundedRect(38, 12, 6, 23, 3, 3)
        painter.drawRoundedRect(14, 18, 6, 20, 3, 3)
        
        painter.end()
        
        self.tray_icon.setIcon(QIcon(pixmap))
    
    def _create_menu(self):
        """Create tray menu."""
        # Title
        title_action = QAction("HandHalo 手势控制", self.menu)
        title_action.setEnabled(False)
        font = title_action.font()
        font.setBold(True)
        title_action.setFont(font)
        self.menu.addAction(title_action)
        
        self.menu.addSeparator()
        
        # Start/Stop
        self.toggle_action = QAction("▶ 启动", self.menu)
        self.toggle_action.triggered.connect(self._toggle_running)
        self.menu.addAction(self.toggle_action)
        
        # Preview
        self.preview_action = QAction("👁 显示预览", self.menu)
        self.preview_action.triggered.connect(self._show_preview)
        self.menu.addAction(self.preview_action)
        
        self.menu.addSeparator()
        
        # Bindings submenu
        bindings_menu = self.menu.addMenu("🎯 绑定配置")
        
        reload_action = QAction("重新加载配置", bindings_menu)
        reload_action.triggered.connect(self._reload_config)
        bindings_menu.addAction(reload_action)
        
        edit_action = QAction("编辑配置...", bindings_menu)
        edit_action.triggered.connect(self._edit_config)
        bindings_menu.addAction(edit_action)
        
        self.menu.addSeparator()
        
        # About
        about_action = QAction("ℹ 关于", self.menu)
        about_action.triggered.connect(self._show_about)
        self.menu.addAction(about_action)
        
        # Exit
        exit_action = QAction("✕ 退出", self.menu)
        exit_action.triggered.connect(self._exit)
        self.menu.addAction(exit_action)
    
    def _on_tray_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_preview()
    
    def _toggle_running(self):
        """Toggle running state."""
        if self.is_running:
            self._stop()
        else:
            self._start()
    
    def _start(self):
        """Start gesture recognition."""
        self.worker.start()
        self.is_running = True
        self.toggle_action.setText("⏹ 停止")
        self.tray_icon.showMessage(
            "HandHalo",
            "手势识别已启动\n拳头=截图  食指=鼠标  OK=播放/暂停",
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )
    
    def _stop(self):
        """Stop gesture recognition."""
        self.worker.stop()
        self.is_running = False
        self.toggle_action.setText("▶ 启动")
    
    def _show_preview(self):
        """Show gesture preview window."""
        if self.preview_window is None:
            self.preview_window = GesturePreviewWindow(
                self.worker.detector,
                self.worker.recognizer,
                self.worker.action_recognizer,
                self.config_manager.config
            )
            self.preview_window.gesture_event.connect(self._on_preview_gesture)
            self.preview_window.action_event.connect(self._on_preview_action)
        
        self.preview_window.show()
        self.preview_window.start()
    
    def _on_preview_gesture(self, event):
        """Handle gesture from preview window."""
        self.worker.binding_engine.handle_gesture(event)
    
    def _on_preview_action(self, event):
        """Handle action from preview window."""
        self.worker.binding_engine.handle_action(event)
    
    def _on_status_changed(self, status):
        """Handle status change."""
        self.tray_icon.setToolTip(f"HandHalo - {status}")
    
    def _on_action_result(self, name, result):
        """Handle action result."""
        if result.success:
            # Show notification for successful actions
            if name in ["截图", "播放/暂停"]:
                self.tray_icon.showMessage(
                    name,
                    result.message,
                    QSystemTrayIcon.MessageIcon.Information,
                    1500
                )
    
    def _reload_config(self):
        """Reload configuration."""
        self.config_manager.load()
        self.worker.binding_engine.load_bindings(
            self.config_manager.get_enabled_bindings()
        )
        self.tray_icon.showMessage(
            "HandHalo",
            "配置已重新加载",
            QSystemTrayIcon.MessageIcon.Information,
            1500
        )
    
    def _edit_config(self):
        """Open config file for editing."""
        config_path = os.path.abspath(self.config_manager.config_path)
        if os.path.exists(config_path):
            os.startfile(config_path)
        else:
            # Create default config
            self.config_manager.save()
            os.startfile(config_path)
    
    def _show_about(self):
        """Show about dialog."""
        dialog = AboutDialog()
        dialog.exec()
    
    def _exit(self):
        """Exit application."""
        self._stop()
        if self.preview_window:
            self.preview_window.close()
        self.app.quit()
    
    def run(self):
        """Run the application."""
        self.tray_icon.show()
        self.tray_icon.showMessage(
            "HandHalo",
            "手势控制系统已启动\n双击图标显示预览窗口",
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )
        
        # Auto-start if configured
        # self._start()
        
        sys.exit(self.app.exec())


def main():
    """Main entry point for tray app."""
    app = TrayApplication()
    app.run()


if __name__ == "__main__":
    main()
