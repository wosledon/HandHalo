"""Camera management utilities."""

import cv2
from typing import List, Tuple, Optional


class CameraManager:
    """Manage camera devices."""
    
    @staticmethod
    def list_cameras(max_cameras: int = 10) -> List[Tuple[int, str]]:
        """List available camera devices.
        
        Returns:
            List of (index, name) tuples
        """
        cameras = []
        
        for i in range(max_cameras):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)  # Use DirectShow on Windows
            if cap.isOpened():
                # Try to read a frame
                ret, _ = cap.read()
                if ret:
                    # Get camera info if available
                    name = f"Camera {i}"
                    
                    # Try to get camera name (platform specific)
                    try:
                        # On Windows, we can try to get the device name
                        # This is a simplified version
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        name = f"Camera {i} ({width}x{height})"
                    except:
                        pass
                    
                    cameras.append((i, name))
                
                cap.release()
        
        return cameras
    
    @staticmethod
    def test_camera(camera_id: int, width: int = 640, height: int = 480) -> bool:
        """Test if a camera is working.
        
        Args:
            camera_id: Camera device index
            width: Desired width
            height: Desired height
            
        Returns:
            True if camera is working
        """
        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            return False
        
        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # Try to read frames
        success = False
        for _ in range(5):  # Try a few times
            ret, frame = cap.read()
            if ret and frame is not None and frame.size > 0:
                success = True
                break
        
        cap.release()
        return success
    
    @staticmethod
    def get_camera_resolution(camera_id: int) -> Optional[Tuple[int, int]]:
        """Get camera's current resolution.
        
        Args:
            camera_id: Camera device index
            
        Returns:
            (width, height) or None
        """
        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            return None
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        cap.release()
        return (width, height)
