<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# Motion Detection Project Instructions

This is a Python-based motion detection system that integrates with Google Nest cameras for automated surveillance and AI-powered object detection.

## Project Context
- **Main Technology**: Python with OpenCV for computer vision
- **Camera Integration**: Google Nest cam API and video streaming
- **AI Framework**: YOLO (Ultralytics) for object detection
- **Architecture**: Modular design with separate handlers for motion detection, AI analysis, and notifications

## Code Style Guidelines
- Follow PEP 8 Python style conventions
- Use type hints for all function parameters and return values
- Implement comprehensive error handling with try-catch blocks
- Add docstrings to all classes and functions
- Use logging instead of print statements for debugging
- Prefer composition over inheritance for component design

## Key Components
1. **Motion Detection**: Use OpenCV background subtraction and contour analysis
2. **Camera Handling**: Implement robust video stream management with reconnection logic
3. **AI Integration**: Use pre-trained YOLO models for object detection and classification
4. **Notification System**: Support multiple notification channels (email, desktop, webhooks)
5. **Configuration Management**: Use environment variables and config files for settings

## Security Considerations
- Store sensitive credentials in environment variables
- Implement secure API token handling for Google Nest integration
- Add input validation for all external data sources
- Use secure communication protocols for camera streams

## Performance Guidelines
- Implement efficient frame processing to minimize CPU usage
- Use threading for concurrent operations (motion detection, AI analysis, notifications)
- Add configurable frame rate limits and processing intervals
- Implement memory management for long-running processes

## Testing Approach
- Write unit tests for core motion detection algorithms
- Mock external dependencies (camera streams, AI models) in tests
- Test error scenarios and edge cases
- Include integration tests for complete workflows
