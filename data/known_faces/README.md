# Face Recognition System Setup Guide

## How to Add Known People

1. **Add Photos to Known Faces Folder**
   - Location: `/Users/accedolab1/Desktop/Hackathon/data/known_faces/`
   - Supported formats: .jpg, .jpeg, .png, .bmp
   - Naming: Use the person's name as filename (e.g., `john_doe.jpg`, `jane_smith.png`)

2. **Photo Requirements**
   - Clear, front-facing photos work best
   - One face per image
   - Good lighting
   - Minimum 100x100 pixels
   - Avoid sunglasses or face coverings

3. **Example File Names**
   ```
   john_doe.jpg
   jane_smith.png
   alice_johnson.jpg
   bob_wilson.png
   ```

## How the System Works

1. **Face Detection**: Uses OpenCV to detect faces in video
2. **Face Recognition**: Compares detected faces with known templates
3. **Email Notifications**: Sends emails when faces are detected
   - Known person: "Known Person Detected: [Name]"
   - Unknown person: "Unknown Person Detected"

## Running the System

```bash
# Run with webcam
python simple_face_recognition.py

# Run with video file
python simple_face_recognition.py video.mp4

# Run with IP camera
python simple_face_recognition.py http://192.168.1.100:8080/video
```

## Controls
- `q` - Quit
- `r` - Reload known faces (after adding new photos)
- `s` - Show statistics
- `t` - Test email notification

## Email Configuration
Check your `.env` file for email settings:
```
EMAIL_FROM=your_email@example.com
EMAIL_PASSWORD=your_app_password
EMAIL_TO=recipient@example.com
```
