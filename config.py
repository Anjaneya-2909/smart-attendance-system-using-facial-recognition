"""
Configuration file for Smart Attendance System
Easy to modify settings without changing code
"""
import os

class Config:
    # Database Configuration
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_NAME = os.getenv('DB_NAME', 'smart_attendance')
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'attendance-system-secret-key-change-in-production')
    
    # Face Recognition Settings
    HAARCASCADE_PATH = "Haarcascade/haarcascade_frontalface_default.xml"
    TRAINING_IMAGE_PATH = "TrainingImage"
    TRAINED_MODEL_PATH = "Trained_Model/Trainner.yml"
    LABEL_ENCODER_PATH = "label_encoder.pkl"
    STUDENT_DETAILS_CSV = "Student_Details/StudentDetails.csv"
    UNKNOWN_IMAGE_PATH = "ImageUnknown"
    
    # Face Capture Settings
    FACE_SAMPLES_REQUIRED = 250  # Number of face samples to capture
    FACE_DETECTION_SCALE = 1.3
    FACE_DETECTION_NEIGHBORS = 5
    
    # Attendance Time Settings (in minutes from midnight)
    EARLY_COMING_END = 600  # 10:00 AM
    LATE_COMING_END = 720   # 12:00 PM
    AFTERNOON_END = 960     # 4:00 PM
    
    # Face Recognition Threshold
    RECOGNITION_CONFIDENCE_THRESHOLD = 48  # Lower = more strict
    UNKNOWN_FACE_THRESHOLD = 55
    
    # SMS Configuration (Fast2SMS)
    SMS_API_URL = "https://www.fast2sms.com/dev/bulkV2"
    SMS_API_KEY = os.getenv('SMS_API_KEY', 'SUHwmDgj0saolAiE2q9k31VbZQvxM4WdIOTX8RJhG7cypYBtnK8seC061N4StODgYGbTaK53W2qcPFHI')
    SMS_ENABLED = True  # Set to False to disable SMS
    
    # Admin Credentials (should be moved to database in production)
    ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin')  # Change this!
    
    # Application Settings
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # Attendance Detection
    DETECTION_FRAMES_REQUIRED = 50  # Frames to detect before marking attendance

