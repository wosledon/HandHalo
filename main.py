"""HandHalo - 手势识别绑定控制系统

通过摄像头识别手势，绑定各种操作如截图、音量控制、鼠标控制等。

Usage:
    python main.py                    # 启动系统托盘应用
    python main.py --preview          # 启动并显示预览窗口
    python main.py --config <path>    # 使用指定配置文件
    python main.py --list-cameras     # 列出可用摄像头
    python main.py --camera <id>      # 使用指定摄像头
"""

import sys
import os
import click

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils.camera import CameraManager


@click.command()
@click.option('--preview', '-p', is_flag=True, help='启动时显示预览窗口')
@click.option('--config', '-c', default='configs/default.json', help='配置文件路径')
@click.option('--camera', '-d', type=int, default=0, help='摄像头设备ID')
@click.option('--list-cameras', '-l', is_flag=True, help='列出可用摄像头')
@click.option('--width', '-w', type=int, default=640, help='摄像头宽度')
@click.option('--height', '-h', type=int, default=480, help='摄像头高度')
@click.option('--start', '-s', is_flag=True, help='自动启动手势识别')
def main(preview, config, camera, list_cameras, width, height, start):
    """HandHalo - 手势识别绑定控制系统"""
    
    # List cameras
    if list_cameras:
        print("正在搜索可用摄像头...")
        cameras = CameraManager.list_cameras()
        
        if not cameras:
            print("未找到可用摄像头")
            return
        
        print(f"\n找到 {len(cameras)} 个摄像头:")
        for cam_id, cam_name in cameras:
            print(f"  [{cam_id}] {cam_name}")
        
        print("\n使用 --camera <ID> 选择指定摄像头")
        return
    
    # Update config with command line options
    from src.core.config_manager import ConfigManager
    
    config_manager = ConfigManager(config)
    config_manager.load()
    
    # Override with command line options
    config_manager.config.camera.device_id = camera
    config_manager.config.camera.width = width
    config_manager.config.camera.height = height
    
    print(f"HandHalo 启动中...")
    print(f"配置文件: {config}")
    print(f"摄像头: {camera} ({width}x{height})")
    
    # Test camera
    print("\n正在测试摄像头...")
    if not CameraManager.test_camera(camera, width, height):
        print(f"错误: 无法打开摄像头 {camera}")
        print("使用 --list-cameras 查看可用摄像头")
        return
    print("摄像头测试通过!")
    
    # Start application
    from src.ui.tray_app import TrayApplication
    from PyQt6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    tray_app = TrayApplication()
    
    # Override config
    tray_app.config_manager = config_manager
    tray_app.worker.config_manager = config_manager
    
    # Show preview if requested
    if preview:
        tray_app._show_preview()
    
    # Auto-start if requested
    if start:
        tray_app._start()
    
    tray_app.tray_icon.show()
    tray_app.tray_icon.showMessage(
        "HandHalo",
        "手势控制系统已启动\n双击图标显示预览窗口",
        tray_app.tray_icon.MessageIcon.Information,
        3000
    )
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
