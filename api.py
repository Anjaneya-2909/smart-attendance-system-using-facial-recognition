"""
REST API endpoints for mobile/remote access
Enhanced with rate limiting and safe database connections
"""
from flask import Blueprint, jsonify, request, session
from utils import get_db_connection
from enhancements import get_db_connection_safe, rate_limit
import pandas as pd
from datetime import datetime
import logging

def login_required_api(f):
    """API login decorator"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

logger = logging.getLogger(__name__)

api = Blueprint('api', __name__, url_prefix='/api')


@api.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Smart Attendance System API is running',
        'timestamp': datetime.now().isoformat()
    })


@api.route('/students', methods=['GET'])
@login_required_api
@rate_limit(max_per_minute=30)
def get_students():
    """Get all students"""
    try:
        from config import Config
        df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
        students = df.to_dict('records')
        return jsonify({
            'success': True,
            'count': len(students),
            'students': students
        })
    except Exception as e:
        logger.error(f"Error fetching students: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api.route('/attendance/<roll_number>', methods=['GET'])
@login_required_api
@rate_limit(max_per_minute=30)
def get_student_attendance(roll_number):
    """Get attendance for a specific student"""
    try:
        conn = get_db_connection_safe()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM attendance WHERE rno = %s ORDER BY date1 DESC", (roll_number,))
        records = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'roll_number': roll_number,
            'count': len(records),
            'attendance': records
        })
    except Exception as e:
        logger.error(f"Error fetching attendance: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api.route('/attendance/stats', methods=['GET'])
@login_required_api
@rate_limit(max_per_minute=30)
def get_attendance_stats():
    """Get overall attendance statistics"""
    try:
        conn = get_db_connection_safe()
        cursor = conn.cursor()
        
        # Total attendance records
        cursor.execute("SELECT COUNT(*) as total FROM attendance")
        total_records = cursor.fetchone()[0]
        
        # Today's attendance
        today = datetime.now().strftime('%d-%m-%Y')
        cursor.execute("SELECT COUNT(*) as today FROM attendance WHERE date1 = %s", (today,))
        today_count = cursor.fetchone()[0]
        
        # This month's attendance
        current_month = datetime.now().strftime('%B')
        cursor.execute("SELECT COUNT(*) as month FROM attendance WHERE m1 = %s", (current_month,))
        month_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_records': total_records,
                'today_attendance': today_count,
                'month_attendance': month_count,
                'current_month': current_month
            }
        })
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api.route('/attendance/mark', methods=['POST'])
@login_required_api
@rate_limit(max_per_minute=10)
def mark_attendance_api():
    """Mark attendance via API (for testing or alternative methods)"""
    try:
        data = request.get_json()
        roll_number = data.get('roll_number')
        time_stamp = data.get('time', datetime.now().strftime('%H:%M:%S'))
        date = data.get('date', datetime.now().strftime('%d-%m-%Y'))
        
        if not roll_number:
            return jsonify({
                'success': False,
                'error': 'Roll number is required'
            }), 400
        
        # Validate roll number
        from enhancements import validate_roll_number
        is_valid, message = validate_roll_number(roll_number)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': message
            }), 400
        
        conn = get_db_connection_safe()
        cursor = conn.cursor()
        
        # Check if already marked today
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE rno = %s AND date1 = %s", 
                      (roll_number, date))
        count = cursor.fetchone()[0]
        
        if count == 0:
            status = 'Manual Entry'
            month = datetime.now().strftime('%B')
            cursor.execute(
                "INSERT INTO attendance(rno, in_time, in_status, date1, m1) VALUES (%s, %s, %s, %s, %s)",
                (roll_number, time_stamp, status, date, month)
            )
            conn.commit()
            cursor.close()
            conn.close()
            
            return jsonify({
                'success': True,
                'message': 'Attendance marked successfully',
                'roll_number': roll_number,
                'time': time_stamp,
                'date': date
            })
        else:
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'error': 'Attendance already marked for today'
            }), 400
            
    except Exception as e:
        logger.error(f"Error marking attendance: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

