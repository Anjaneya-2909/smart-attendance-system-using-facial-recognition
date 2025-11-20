"""
Additional enhancements for production readiness
"""
from functools import wraps
from flask import request, jsonify
import re
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def validate_roll_number(roll_number):
    """Validate roll number format"""
    if not roll_number or not isinstance(roll_number, str):
        return False, "Roll number is required"
    if len(roll_number.strip()) < 1 or len(roll_number.strip()) > 20:
        return False, "Roll number must be between 1 and 20 characters"
    if not roll_number.strip().isdigit():
        return False, "Roll number should contain only digits"
    return True, "Valid"


def validate_name(name):
    """Validate student name"""
    if not name or not isinstance(name, str):
        return False, "Name is required"
    name = name.strip()
    if len(name) < 2 or len(name) > 50:
        return False, "Name must be between 2 and 50 characters"
    if not re.match(r'^[a-zA-Z\s]+$', name):
        return False, "Name should contain only letters and spaces"
    return True, "Valid"


def validate_phone_number(phone):
    """Validate phone number"""
    if not phone or not isinstance(phone, str):
        return False, "Phone number is required"
    phone = phone.strip()
    # Remove common separators
    phone = phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')
    if not phone.isdigit():
        return False, "Phone number should contain only digits"
    if len(phone) < 10 or len(phone) > 15:
        return False, "Phone number must be between 10 and 15 digits"
    return True, "Valid"


def validate_date(date_string):
    """Validate date format (dd-mm-yyyy)"""
    try:
        datetime.strptime(date_string, '%d-%m-%Y')
        return True, "Valid"
    except ValueError:
        return False, "Date must be in dd-mm-yyyy format"


def rate_limit(max_per_minute=60):
    """Simple rate limiting decorator"""
    from collections import defaultdict
    from time import time
    
    calls = defaultdict(list)
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get client IP
            client_ip = request.remote_addr
            now = time()
            
            # Clean old entries
            calls[client_ip] = [t for t in calls[client_ip] if now - t < 60]
            
            # Check rate limit
            if len(calls[client_ip]) >= max_per_minute:
                return jsonify({
                    'success': False,
                    'error': 'Rate limit exceeded. Please try again later.'
                }), 429
            
            # Add current call
            calls[client_ip].append(now)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_db_connection_safe():
    """Get database connection with retry logic"""
    from utils import get_db_connection
    import time
    
    max_retries = 3
    retry_delay = 1
    
    for attempt in range(max_retries):
        try:
            return get_db_connection()
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"Database connection attempt {attempt + 1} failed, retrying...")
                time.sleep(retry_delay)
                retry_delay *= 2  # Exponential backoff
            else:
                logger.error(f"Failed to connect to database after {max_retries} attempts: {str(e)}")
                raise


def calculate_attendance_percentage(roll_number, start_date=None, end_date=None):
    """Calculate attendance percentage for a student"""
    try:
        from utils import get_db_connection
        conn = get_db_connection_safe()
        cursor = conn.cursor()
        
        # Get total working days
        if start_date and end_date:
            # Count unique dates in range
            cursor.execute(
                "SELECT COUNT(DISTINCT date1) FROM attendance WHERE date1 >= %s AND date1 <= %s",
                (start_date, end_date)
            )
            total_days = cursor.fetchone()[0]
        else:
            # Count all unique dates
            cursor.execute("SELECT COUNT(DISTINCT date1) FROM attendance")
            total_days = cursor.fetchone()[0]
        
        # Get present days for student
        if start_date and end_date:
            cursor.execute(
                "SELECT COUNT(DISTINCT date1) FROM attendance WHERE rno = %s AND date1 >= %s AND date1 <= %s",
                (roll_number, start_date, end_date)
            )
        else:
            cursor.execute(
                "SELECT COUNT(DISTINCT date1) FROM attendance WHERE rno = %s",
                (roll_number,)
            )
        present_days = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        if total_days == 0:
            return 0.0
        
        percentage = (present_days / total_days) * 100
        return round(percentage, 2)
        
    except Exception as e:
        logger.error(f"Error calculating attendance percentage: {str(e)}")
        return None


def send_email_notification(to_email, subject, message):
    """Send email notification (requires email configuration)"""
    try:
        from config import Config
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        # Email configuration (add to config.py)
        if not hasattr(Config, 'EMAIL_ENABLED') or not Config.EMAIL_ENABLED:
            return False
        
        msg = MIMEMultipart()
        msg['From'] = Config.EMAIL_FROM
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(message, 'plain'))
        
        server = smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT)
        server.starttls()
        server.login(Config.EMAIL_USER, Config.EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        logger.info(f"Email sent to {to_email}")
        return True
        
    except Exception as e:
        logger.warning(f"Failed to send email: {str(e)}")
        return False


def generate_backup():
    """Generate backup of important data"""
    import os
    import shutil
    from datetime import datetime
    from config import Config
    
    try:
        backup_dir = "backups"
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"backup_{timestamp}")
        os.makedirs(backup_path, exist_ok=True)
        
        # Backup CSV file
        if os.path.exists(Config.STUDENT_DETAILS_CSV):
            shutil.copy2(Config.STUDENT_DETAILS_CSV, backup_path)
        
        # Backup trained model
        if os.path.exists(Config.TRAINED_MODEL_PATH):
            model_backup_dir = os.path.join(backup_path, "Trained_Model")
            os.makedirs(model_backup_dir, exist_ok=True)
            shutil.copy2(Config.TRAINED_MODEL_PATH, model_backup_dir)
        
        # Backup label encoder
        if os.path.exists(Config.LABEL_ENCODER_PATH):
            shutil.copy2(Config.LABEL_ENCODER_PATH, backup_path)
        
        logger.info(f"Backup created at {backup_path}")
        return backup_path
        
    except Exception as e:
        logger.error(f"Error creating backup: {str(e)}")
        return None

