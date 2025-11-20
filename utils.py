"""
Utility functions for the Smart Attendance System
"""
import hashlib
import os
import logging
from functools import wraps
from flask import session, redirect, url_for, flash
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('attendance_system.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password, hashed):
    """Verify password against hash"""
    return hash_password(password) == hashed


def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('admin'))
        return f(*args, **kwargs)
    return decorated_function


def get_db_connection():
    """Create and return database connection"""
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            passwd=Config.DB_PASSWORD,
            port=Config.DB_PORT,
            database=Config.DB_NAME
        )
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}")
        raise


def ensure_directories():
    """Ensure all required directories exist"""
    directories = [
        Config.TRAINING_IMAGE_PATH,
        "Trained_Model",
        "Student_Details",
        Config.UNKNOWN_IMAGE_PATH
    ]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logger.info(f"Ensured directory exists: {directory}")


def format_time(minutes):
    """Convert minutes to HH:MM format"""
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def calculate_attendance_percentage(present_days, total_days):
    """Calculate attendance percentage"""
    if total_days == 0:
        return 0.0
    return round((present_days / total_days) * 100, 2)

