# HandHalo Documentation

## Demo Video

Place your demo video in this folder:

- `video.mp4` - Demo video (both English and Chinese)

## Screenshots

Add screenshots here:
- `screenshot_main.png` - Main interface
- `screenshot_skeleton.png` - Skeleton visualization
- `screenshot_settings.png` - Settings panel

## Usage Examples

### Basic Gestures

1. **Mouse Movement**
   - Extend index finger
   - Move hand to control cursor

2. **Click**
   - Pinch thumb and index finger

3. **Screenshot (Grab Action)**
   - Start with open palm
   - Close hand to fist within 1 second

## Troubleshooting

### Camera not detected
```bash
python main.py --list-cameras
python main.py --camera 1
```

### Gesture not recognized
- Ensure good lighting
- Keep hand within 30-100cm from camera
- Try adjusting detection confidence in config

## Configuration Guide

See `configs/default.json` for all available options.
