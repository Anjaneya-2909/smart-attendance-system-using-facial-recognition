"""
ADVANCED Smart Attendance System
Production-ready with advanced features:
- Real-time updates
- Advanced analytics
- Email notifications
- Student portal
- Advanced search
- Attendance percentage
- Automated reports
"""
import csv
from sklearn.preprocessing import LabelEncoder
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, jsonify
from flask_socketio import SocketIO, emit
import numpy as np
import cv2, os
import pandas as pd
from PIL import Image
import time
import pickle
import requests
import calendar
from datetime import datetime, timedelta
from config import Config
from utils import login_required, get_db_connection, ensure_directories
from api import api
from export_utils import export_to_excel, export_to_csv
from enhancements import (
    validate_roll_number, validate_name, validate_phone_number,
    get_db_connection_safe, rate_limit, generate_backup,
    calculate_attendance_percentage, send_email_notification
)
import logging
import json

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
socketio = SocketIO(app, cors_allowed_origins="*")  # Real-time updates

# Register API blueprint
app.register_blueprint(api)

# Ensure directories exist
ensure_directories()
logger.info("Advanced Attendance System initialized successfully")


def get_db():
    """Get database connection with retry"""
    return get_db_connection_safe()


@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@app.route('/adminhome')
@login_required
def adminhome():
    """Admin home page"""
    return render_template('adminhome.html')


@app.route('/dashboard')
@login_required
def dashboard():
    """Advanced dashboard with real-time statistics"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Get overall statistics
        cursor.execute("SELECT COUNT(*) FROM attendance")
        total_attendance = cursor.fetchone()[0]
        
        # Today's attendance
        today = datetime.now().strftime('%d-%m-%Y')
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE date1 = %s", (today,))
        today_attendance = cursor.fetchone()[0]
        
        # This month's attendance
        current_month = datetime.now().strftime('%B')
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE m1 = %s", (current_month,))
        month_attendance = cursor.fetchone()[0]
        
        # Total students
        try:
            df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
            total_students = len(df)
        except:
            total_students = 0
        
        # Recent attendance (last 10 records)
        cursor.execute("SELECT * FROM attendance ORDER BY date1 DESC, in_time DESC LIMIT 10")
        recent_attendance = cursor.fetchall()
        
        # Attendance by status
        cursor.execute("SELECT in_status, COUNT(*) as count FROM attendance WHERE in_status IS NOT NULL GROUP BY in_status")
        status_counts = dict(cursor.fetchall())
        
        # Weekly attendance trend (last 7 days)
        weekly_data = []
        for i in range(6, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime('%d-%m-%Y')
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE date1 = %s", (date,))
            count = cursor.fetchone()[0]
            weekly_data.append({'date': date, 'count': count})
        
        # Top students by attendance
        cursor.execute("""
            SELECT rno, COUNT(*) as attendance_count 
            FROM attendance 
            GROUP BY rno 
            ORDER BY attendance_count DESC 
            LIMIT 5
        """)
        top_students = cursor.fetchall()
        
        # Attendance percentage calculation
        try:
            df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
            student_stats = []
            for _, row in df.iterrows():
                roll = str(row['Roll_Number'])
                percentage = calculate_attendance_percentage(roll)
                student_stats.append({
                    'roll': roll,
                    'name': row['Name'],
                    'percentage': percentage if percentage else 0
                })
            student_stats.sort(key=lambda x: x['percentage'], reverse=True)
        except:
            student_stats = []
        
        cursor.close()
        conn.close()
        
        stats = {
            'total_attendance': total_attendance,
            'today_attendance': today_attendance,
            'month_attendance': month_attendance,
            'total_students': total_students,
            'recent_attendance': recent_attendance,
            'status_counts': status_counts,
            'current_month': current_month,
            'today': today,
            'weekly_data': weekly_data,
            'top_students': top_students,
            'student_stats': student_stats[:10]  # Top 10
        }
        
        return render_template('dashboard_advanced.html', stats=stats)
    except Exception as e:
        logger.error(f"Error loading dashboard: {str(e)}")
        flash(f"Error loading dashboard: {str(e)}", "danger")
        return redirect(url_for('adminhome'))


@app.route('/student_portal')
def student_portal():
    """Student self-service portal"""
    return render_template('student_portal.html')


@app.route('/student_lookup', methods=['POST'])
def student_lookup():
    """Student attendance lookup by roll number"""
    try:
        roll_number = request.form.get('roll_number', '').strip()
        
        if not roll_number:
            flash("Please enter a roll number", "warning")
            return redirect(url_for('student_portal'))
        
        # Validate roll number
        is_valid, message = validate_roll_number(roll_number)
        if not is_valid:
            flash(message, "danger")
            return redirect(url_for('student_portal'))
        
        # Get student info
        try:
            df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
            student_info = df[df['Roll_Number'] == int(roll_number)]
            
            if len(student_info) == 0:
                flash("Student not found", "danger")
                return redirect(url_for('student_portal'))
            
            student_name = student_info['Name'].iloc[0]
        except:
            flash("Error retrieving student information", "danger")
            return redirect(url_for('student_portal'))
        
        # Get attendance records
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM attendance WHERE rno=%s ORDER BY date1 DESC LIMIT 30", (roll_number,))
        attendance_records = cursor.fetchall()
        
        # Calculate statistics
        cursor.execute("SELECT COUNT(DISTINCT date1) FROM attendance WHERE rno=%s", (roll_number,))
        present_days = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT date1) FROM attendance")
        total_days = cursor.fetchone()[0]
        
        attendance_percentage = calculate_attendance_percentage(roll_number)
        
        cursor.close()
        conn.close()
        
        return render_template('student_report.html', 
                             student_name=student_name,
                             roll_number=roll_number,
                             attendance_records=attendance_records,
                             present_days=present_days,
                             total_days=total_days,
                             attendance_percentage=attendance_percentage)
    except Exception as e:
        logger.error(f"Error in student lookup: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('student_portal'))


@app.route('/advanced_search', methods=['GET', 'POST'])
@login_required
def advanced_search():
    """Advanced search with multiple filters"""
    try:
        if request.method == 'POST':
            roll_number = request.form.get('roll_number', '').strip() or None
            start_date = request.form.get('start_date', '').strip() or None
            end_date = request.form.get('end_date', '').strip() or None
            status = request.form.get('status', '').strip() or None
            
            conn = get_db()
            cursor = conn.cursor()
            
            # Build dynamic query
            query = "SELECT * FROM attendance WHERE 1=1"
            params = []
            
            if roll_number:
                query += " AND rno = %s"
                params.append(roll_number)
            
            if start_date:
                query += " AND date1 >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND date1 <= %s"
                params.append(end_date)
            
            if status:
                query += " AND in_status = %s"
                params.append(status)
            
            query += " ORDER BY date1 DESC, in_time DESC LIMIT 100"
            
            cursor.execute(query, tuple(params))
            results = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return render_template('search_results.html', results=results, 
                                 roll_number=roll_number, start_date=start_date,
                                 end_date=end_date, status=status)
        
        return render_template('advanced_search.html')
    except Exception as e:
        logger.error(f"Error in advanced search: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return render_template('advanced_search.html')


@app.route('/analytics')
@login_required
def analytics():
    """Advanced analytics page with charts"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Monthly attendance trend
        cursor.execute("""
            SELECT m1, COUNT(*) as count 
            FROM attendance 
            GROUP BY m1 
            ORDER BY FIELD(m1, 'January', 'February', 'March', 'April', 'May', 'June',
                          'July', 'August', 'September', 'October', 'November', 'December')
        """)
        monthly_data = dict(cursor.fetchall())
        
        # Daily attendance (last 30 days)
        daily_data = []
        for i in range(29, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime('%d-%m-%Y')
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE date1 = %s", (date,))
            count = cursor.fetchone()[0]
            daily_data.append({'date': date, 'count': count})
        
        # Status distribution
        cursor.execute("SELECT in_status, COUNT(*) FROM attendance WHERE in_status IS NOT NULL GROUP BY in_status")
        status_distribution = dict(cursor.fetchall())
        
        # Time-based analysis
        cursor.execute("""
            SELECT 
                CASE 
                    WHEN HOUR(STR_TO_DATE(in_time, '%H:%i:%s')) < 10 THEN 'Early (Before 10 AM)'
                    WHEN HOUR(STR_TO_DATE(in_time, '%H:%i:%s')) < 12 THEN 'Morning (10-12 AM)'
                    WHEN HOUR(STR_TO_DATE(in_time, '%H:%i:%s')) < 16 THEN 'Afternoon (12-4 PM)'
                    ELSE 'Late (After 4 PM)'
                END as time_slot,
                COUNT(*) as count
            FROM attendance
            WHERE in_time IS NOT NULL
            GROUP BY time_slot
        """)
        time_analysis = dict(cursor.fetchall())
        
        cursor.close()
        conn.close()
        
        analytics_data = {
            'monthly_data': monthly_data,
            'daily_data': daily_data,
            'status_distribution': status_distribution,
            'time_analysis': time_analysis
        }
        
        return render_template('analytics.html', data=analytics_data)
    except Exception as e:
        logger.error(f"Error loading analytics: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('dashboard'))


@app.route('/automated_reports')
@login_required
def automated_reports():
    """Automated report generation and scheduling"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Get students with low attendance
        df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
        low_attendance_students = []
        
        for _, row in df.iterrows():
            roll = str(row['Roll_Number'])
            percentage = calculate_attendance_percentage(roll)
            if percentage and percentage < 75:  # Less than 75%
                low_attendance_students.append({
                    'roll': roll,
                    'name': row['Name'],
                    'percentage': percentage,
                    'mobile': row.get('MobileNumber', 'N/A')
                })
        
        # Today's absent students
        today = datetime.now().strftime('%d-%m-%Y')
        cursor.execute("SELECT DISTINCT rno FROM attendance WHERE date1 = %s", (today,))
        present_today = [row[0] for row in cursor.fetchall()]
        
        all_students = df['Roll_Number'].tolist()
        absent_today = [s for s in all_students if str(s) not in present_today]
        
        cursor.close()
        conn.close()
        
        return render_template('automated_reports.html',
                             low_attendance=low_attendance_students,
                             absent_today=absent_today,
                             today=today)
    except Exception as e:
        logger.error(f"Error loading automated reports: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('dashboard'))


@app.route('/send_notifications', methods=['POST'])
@login_required
def send_notifications():
    """Send notifications to students/parents"""
    try:
        notification_type = request.form.get('type')
        roll_numbers = request.form.getlist('roll_numbers')
        
        df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
        sent_count = 0
        
        for roll in roll_numbers:
            try:
                student = df[df['Roll_Number'] == int(roll)]
                if len(student) > 0:
                    name = student['Name'].iloc[0]
                    mobile = student['MobileNumber'].iloc[0]
                    percentage = calculate_attendance_percentage(roll)
                    
                    if notification_type == 'low_attendance':
                        message = f"Dear {name}, Your attendance is {percentage}%. Please improve your attendance."
                    elif notification_type == 'absent_today':
                        message = f"Dear {name}, You were absent today. Please contact the administration."
                    else:
                        message = f"Dear {name}, This is a notification from the attendance system."
                    
                    # Send SMS
                    send_sms(mobile, message)
                    sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to send notification to {roll}: {str(e)}")
        
        flash(f"Notifications sent to {sent_count} students", "success")
        return redirect(url_for('automated_reports'))
    except Exception as e:
        logger.error(f"Error sending notifications: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('automated_reports'))


@app.route('/login', methods=['POST', 'GET'])
def login():
    """Enhanced login with session management"""
    if request.method == 'POST':
        username = request.form.get('uname', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash("Username and password are required", "warning")
            return render_template('admin.html')
        
        if username == Config.ADMIN_USERNAME and password == Config.ADMIN_PASSWORD:
            session['logged_in'] = True
            session['username'] = username
            flash("Welcome Admin", "success")
            logger.info(f"User {username} logged in successfully")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid Credentials Please Try Again", "warning")
            logger.warning(f"Failed login attempt for username: {username}")
            return render_template('admin.html')
    return render_template('admin.html')


@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for('index'))


@app.route("/addback", methods=['POST', 'GET'])
@login_required
def addback():
    """Add student with face capture - with input validation"""
    if request.method == 'POST':
        try:
            Id = request.form.get('rno', '').strip()
            name = request.form.get('name', '').strip()
            pno = request.form.get('pno', '').strip()
            
            # Validate inputs
            is_valid, message = validate_roll_number(Id)
            if not is_valid:
                flash(message, "danger")
                return render_template("updatedata.html")
            
            is_valid, message = validate_name(name)
            if not is_valid:
                flash(message, "danger")
                return render_template("updatedata.html")
            
            is_valid, message = validate_phone_number(pno)
            if not is_valid:
                flash(message, "danger")
                return render_template("updatedata.html")
            
            # Check if roll number already exists
            try:
                df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
                val = df.Roll_Number.values
                if Id in str(val):
                    flash("Roll number already exists", "danger")
                    return render_template("updatedata.html")
            except Exception as e:
                logger.warning(f"Error reading CSV: {str(e)}")
            
            # Start face capture
            cam = cv2.VideoCapture(0)
            if not cam.isOpened():
                flash("Camera not available. Please check your camera connection.", "danger")
                return render_template("updatedata.html")
            
            detector = cv2.CascadeClassifier(Config.HAARCASCADE_PATH)
            sampleNum = 0
            
            while True:
                ret, img = cam.read()
                if not ret:
                    break
                    
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = detector.detectMultiScale(gray, Config.FACE_DETECTION_SCALE, Config.FACE_DETECTION_NEIGHBORS)
                
                for (x, y, w, h) in faces:
                    cv2.rectangle(img, (x, y), (x + w, y + h), (255, 0, 0), 2)
                    sampleNum += 1
                    filename = f"{Config.TRAINING_IMAGE_PATH}/{name}.{Id}.{sampleNum}.jpg"
                    cv2.imwrite(filename, gray[y:y + h, x:x + w])
                
                cv2.imshow('Capturing Face - Press Q to quit', img)
                if cv2.waitKey(100) & 0xFF == ord('q') or sampleNum >= Config.FACE_SAMPLES_REQUIRED:
                    break
            
            cam.release()
            cv2.destroyAllWindows()
            
            # Save student details
            row = [Id, name, pno]
            with open(Config.STUDENT_DETAILS_CSV, 'a+', newline='') as csvFile:
                writer = csv.writer(csvFile)
                writer.writerow(row)
            
            flash(f"Captured {sampleNum} images successfully! Don't forget to train the model.", "success")
            logger.info(f"Student {name} (Roll: {Id}) added successfully")
            return render_template("updatedata.html")
            
        except Exception as e:
            logger.error(f"Error adding student: {str(e)}")
            flash(f"Error: {str(e)}", "danger")
            return render_template("updatedata.html")
    
    return render_template("updatedata.html")


@app.route('/trainback')
@login_required
def trainback():
    """Train face recognition model"""
    try:
        le = LabelEncoder()
        faces, Id = getImagesAndLabels(Config.TRAINING_IMAGE_PATH)
        
        if len(faces) == 0:
            flash("No training images found. Please add students first.", "warning")
            return redirect(url_for('addback'))
        
        Id = le.fit_transform(Id)
        
        with open(Config.LABEL_ENCODER_PATH, 'wb') as output:
            pickle.dump(le, output)
        
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.train(faces, np.array(Id))
        recognizer.save(Config.TRAINED_MODEL_PATH)
        
        try:
            backup_path = generate_backup()
            if backup_path:
                logger.info(f"Backup created at {backup_path}")
        except Exception as e:
            logger.warning(f"Backup creation failed: {str(e)}")
        
        flash(f"Model trained successfully with {len(faces)} images!", "success")
        logger.info("Face recognition model trained successfully")
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        logger.error(f"Error training model: {str(e)}")
        flash(f"Error training model: {str(e)}", "danger")
        return redirect(url_for('adminhome'))


def getImagesAndLabels(path):
    """Get images and labels from training directory"""
    imagePaths = [os.path.join(path, f) for f in os.listdir(path) if f.endswith('.jpg')]
    faces = []
    Ids = []
    
    for imagePath in imagePaths:
        try:
            pilImage = Image.open(imagePath).convert('L')
            imageNp = np.array(pilImage, 'uint8')
            Id = str(os.path.split(imagePath)[-1].split(".")[1])
            faces.append(imageNp)
            Ids.append(Id)
        except Exception as e:
            logger.warning(f"Error processing image {imagePath}: {str(e)}")
            continue
    
    return faces, Ids


@app.route('/view_students')
@login_required
def view_students():
    """View all students"""
    try:
        df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
        return render_template('view_students.html', col_name=df.columns, row_val=list(df.values.tolist()))
    except Exception as e:
        logger.error(f"Error viewing students: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('adminhome'))


@app.route('/admin')
def admin():
    """Admin login page"""
    return render_template('admin.html')


@app.route('/viewreport', methods=['POST', 'GET'])
@login_required
def viewreport():
    """View attendance reports"""
    try:
        if request.method == "POST":
            opt = request.form.get('opt')
            rno = request.form.get('rno', '').strip()
            
            if not rno:
                flash("Please provide a date or month", "warning")
                return render_template('view_reports.html')
            
            conn = get_db()
            cursor = conn.cursor()
            
            if opt == "day":
                sql = "SELECT * FROM attendance WHERE date1 = %s ORDER BY in_time"
                msg = 'Day Attendance Report'
            else:
                sql = "SELECT * FROM attendance WHERE m1 = %s ORDER BY date1 DESC, in_time"
                msg = 'Month Attendance Report'
            
            cursor.execute(sql, (rno,))
            data = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            if data:
                return render_template('viewstudentreport.html', data=data, msg=msg, a=rno)
            else:
                return render_template('view_reports.html', msg="No data found for the given input.", a=rno)
        
        return render_template('view_reports.html')
    except Exception as e:
        logger.error(f"Error viewing report: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return render_template('view_reports.html')


@app.route('/export', methods=['POST'])
@login_required
def export_report():
    """Export attendance report to Excel or CSV"""
    try:
        export_type = request.form.get('export_type', 'excel')
        roll_number = request.form.get('roll_number', '').strip() or None
        date = request.form.get('date', '').strip() or None
        month = request.form.get('month', '').strip() or None
        
        if export_type == 'excel':
            filename = export_to_excel(roll_number, date, month)
            return send_file(filename, as_attachment=True, download_name='attendance_report.xlsx')
        else:
            filename = export_to_csv(roll_number, date, month)
            return send_file(filename, as_attachment=True, download_name='attendance_report.csv')
            
    except Exception as e:
        logger.error(f"Error exporting report: {str(e)}")
        flash(f"Error exporting report: {str(e)}", "danger")
        return redirect(url_for('viewreport'))


@app.route('/prediction')
def prediction():
    """Face recognition attendance marking"""
    try:
        if not os.path.exists(Config.TRAINED_MODEL_PATH):
            flash("Model not trained yet. Please train the model first.", "warning")
            return redirect(url_for('adminhome'))
        
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(Config.TRAINED_MODEL_PATH)
        faceCascade = cv2.CascadeClassifier(Config.HAARCASCADE_PATH)
        
        with open(Config.LABEL_ENCODER_PATH, 'rb') as pkl_file:
            le = pickle.load(pkl_file)
        
        data = pd.read_csv(Config.STUDENT_DETAILS_CSV)
        
        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            flash("Camera not available. Please check your camera connection.", "danger")
            return redirect(url_for('adminhome'))
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        det = 0
        
        while True:
            ret, im = cam.read()
            if not ret:
                break
                
            gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            faces = faceCascade.detectMultiScale(gray, 1.2, 5)
            
            for (x, y, w, h) in faces:
                cv2.rectangle(im, (x, y), (x + w, y + h), (225, 0, 0), 2)
                Id, conf = recognizer.predict(gray[y:y + h, x:x + w])
                
                if conf > Config.RECOGNITION_CONFIDENCE_THRESHOLD:
                    s_name = "Unknown"
                else:
                    det += 1
                    tt = le.inverse_transform([Id])[0]
                    r1 = int(tt)
                    rno = str(tt)
                    
                    student_info = data[data['Roll_Number'] == r1]
                    if len(student_info) > 0:
                        s_name = student_info['Name'].iloc[0]
                        mobile_number = student_info['MobileNumber'].iloc[0]
                    else:
                        s_name = "Unknown"
                        mobile_number = None
                    
                    if det == Config.DETECTION_FRAMES_REQUIRED:
                        mark_attendance(rno, s_name, mobile_number, data)
                        # Emit real-time update
                        socketio.emit('attendance_marked', {
                            'roll_number': rno,
                            'name': s_name,
                            'time': datetime.now().strftime('%H:%M:%S')
                        })
                        det = 0
                
                if conf > Config.UNKNOWN_FACE_THRESHOLD:
                    noOfFile = len([f for f in os.listdir(Config.UNKNOWN_IMAGE_PATH) if f.endswith('.jpg')]) + 1
                    cv2.imwrite(f"{Config.UNKNOWN_IMAGE_PATH}/Image{noOfFile}.jpg", im[y:y + h, x:x + w])
                
                cv2.putText(im, str(s_name), (x, y + h), font, 1, (255, 255, 255), 2)
            
            cv2.imshow('Attendance System - Press Q to quit', im)
            if cv2.waitKey(1) == ord('q'):
                break
        
        cam.release()
        cv2.destroyAllWindows()
        flash("Attendance session ended", "info")
        return redirect(url_for('index'))
        
    except Exception as e:
        logger.error(f"Error in face recognition: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('adminhome'))


def mark_attendance(rno, student_name, mobile_number, data):
    """Mark attendance in database - with safe connection"""
    try:
        ts = time.time()
        timeStamp = datetime.fromtimestamp(ts).strftime('%H:%M:%S')
        in_time_minutes = int(timeStamp.split(':')[0]) * 60 + int(timeStamp.split(':')[1])
        date1 = datetime.now().strftime('%d-%m-%Y')
        m1 = datetime.now().strftime("%B")
        
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE rno=%s AND date1=%s", (rno, date1))
        count = cursor.fetchone()[0]
        
        if in_time_minutes <= Config.EARLY_COMING_END:
            if count == 0:
                status = 'Early Coming'
                cursor.execute(
                    "INSERT INTO attendance(rno, in_time, in_status, date1, m1) VALUES (%s, %s, %s, %s, %s)",
                    (rno, timeStamp, status, date1, m1)
                )
                conn.commit()
                send_sms(mobile_number, f"{student_name} attended on time at {timeStamp}.")
            else:
                update_out_time(conn, cursor, rno, date1, timeStamp, 'Early Out', student_name, mobile_number)
                
        elif Config.EARLY_COMING_END < in_time_minutes <= Config.LATE_COMING_END:
            if count == 0:
                status = 'Late Coming'
                cursor.execute(
                    "INSERT INTO attendance(rno, in_time, in_status, date1, m1) VALUES (%s, %s, %s, %s, %s)",
                    (rno, timeStamp, status, date1, m1)
                )
                conn.commit()
                send_sms(mobile_number, f"{student_name} attended late at {timeStamp}.")
            else:
                update_out_time(conn, cursor, rno, date1, timeStamp, 'Early Out', student_name, mobile_number)
                
        elif Config.LATE_COMING_END < in_time_minutes <= Config.AFTERNOON_END:
            if count == 0:
                status = 'Afternoon Come'
                cursor.execute(
                    "INSERT INTO attendance(rno, in_time, in_status, date1, m1) VALUES (%s, %s, %s, %s, %s)",
                    (rno, timeStamp, status, date1, m1)
                )
                conn.commit()
                send_sms(mobile_number, f"{student_name} attended afternoon session at {timeStamp}.")
            else:
                update_out_time(conn, cursor, rno, date1, timeStamp, 'Early Out', student_name, mobile_number)
        else:
            update_out_time(conn, cursor, rno, date1, timeStamp, 'Perfect Out', student_name, mobile_number)
        
        cursor.close()
        conn.close()
        logger.info(f"Attendance marked for {student_name} (Roll: {rno})")
        
    except Exception as e:
        logger.error(f"Error marking attendance: {str(e)}")
        try:
            cursor.close()
            conn.close()
        except:
            pass


def update_out_time(conn, cursor, rno, date1, timeStamp, status, student_name, mobile_number):
    """Update out time for attendance"""
    try:
        cursor.execute(
            "UPDATE attendance SET out_time=%s, out_status=%s WHERE rno=%s AND date1=%s",
            (timeStamp, status, rno, date1)
        )
        conn.commit()
        send_sms(mobile_number, f"{student_name} left at {timeStamp} ({status}).")
    except Exception as e:
        logger.error(f"Error updating out time: {str(e)}")


def send_sms(mobile_number, message):
    """Send SMS notification"""
    if not Config.SMS_ENABLED or not mobile_number:
        return
    
    try:
        data1 = {
            "route": "q",
            "message": message,
            "language": "english",
            "flash": 0,
            "numbers": str(mobile_number),
        }
        
        headers = {
            "authorization": Config.SMS_API_KEY,
            "Content-Type": "application/json"
        }
        
        response = requests.post(Config.SMS_API_URL, headers=headers, json=data1, timeout=5)
        logger.info(f"SMS sent to {mobile_number}: {response.status_code}")
    except Exception as e:
        logger.warning(f"Failed to send SMS: {str(e)}")


@app.route('/viewdata', methods=['POST', 'GET'])
def viewdata():
    """View attendance data"""
    try:
        rno = None
        
        if request.method == 'POST':
            rno = request.form.get('rno', '').strip()
        
        if rno:
            is_valid, message = validate_roll_number(rno)
            if not is_valid:
                flash(message, "warning")
                return render_template('viewdata.html')
            
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM attendance WHERE rno=%s ORDER BY date1 DESC", (rno,))
            data = cursor.fetchall()
            cursor.close()
            conn.close()
            
            if data:
                return render_template('viewalldata.html', data=data)
            else:
                return render_template('viewdata.html', data=[], message="No attendance records found for this roll number.")
        
        return render_template('viewdata.html')
    except Exception as e:
        logger.error(f"Error viewing data: {str(e)}")
        flash(f"Error: {str(e)}", "danger")
        return render_template('viewdata.html')


@app.route("/marksback", methods=['POST', 'GET'])
@login_required
def marksback():
    """Add student marks - with validation"""
    if request.method == 'POST':
        try:
            rno = request.form.get('rno', '').strip()
            name = request.form.get('name', '').strip()
            pno = request.form.get('pno', '').strip()
            mid = request.form.get('mid', '').strip()
            sem = request.form.get('sem', '').strip()
            year = request.form.get('year', '').strip()
            
            is_valid, message = validate_roll_number(rno)
            if not is_valid:
                flash(message, "danger")
                return render_template('addmarks.html')
            
            is_valid, message = validate_name(name)
            if not is_valid:
                flash(message, "danger")
                return render_template('addmarks.html')
            
            is_valid, message = validate_phone_number(pno)
            if not is_valid:
                flash(message, "danger")
                return render_template('addmarks.html')
            
            dic = request.form
            data = {}
            m = {}
            
            for key, value in dic.to_dict().items():
                if "member" in key:
                    data[key] = value
                if "merks" in key:
                    m[key] = value
            
            subjects = [(k, data[k]) for k in data]
            marks = [(k, m[k]) for k in m]
            x = [i[1] for i in subjects]
            y = [i[1] for i in marks]
            
            if len(x) == 0 or len(y) == 0:
                flash("Please add at least one subject and mark", "warning")
                return render_template('addmarks.html')
            
            date1 = datetime.now().strftime('%d-%m-%Y')
            mcomp = year + sem + mid
            
            df = pd.read_csv(Config.STUDENT_DETAILS_CSV)
            val = df.Roll_Number.values
            
            if rno not in str(val):
                flash("Roll number not found in student database", "danger")
                return render_template("addmarks.html")
            
            conn = get_db()
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM mid_results WHERE rno=%s AND mcomp=%s", (rno, mcomp))
            count = cursor.fetchone()[0]
            
            if count == 0:
                for i in range(len(x)):
                    sub_lists = str(x[i])
                    mrk_lists = str(y[i])
                    cursor.execute(
                        "INSERT INTO mid_results(sname, rno, pno, year, sem, section, subject, marks, d1, mcomp) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        (name, rno, pno, year, sem, mid, sub_lists, mrk_lists, date1, mcomp)
                    )
                    conn.commit()
                
                cursor.close()
                conn.close()
                
                flash("Marks added successfully", "success")
                logger.info(f"Marks added for {name} (Roll: {rno})")
            else:
                cursor.close()
                conn.close()
                flash("Marks already exist for this combination", "warning")
            
            return render_template('addmarks.html')
            
        except Exception as e:
            logger.error(f"Error adding marks: {str(e)}")
            flash(f"Error: {str(e)}", "danger")
            return render_template('addmarks.html')
    
    return render_template('addmarks.html')


@app.route('/backup', methods=['POST'])
@login_required
def create_backup():
    """Create backup of system data"""
    try:
        backup_path = generate_backup()
        if backup_path:
            flash(f"Backup created successfully at {backup_path}", "success")
            logger.info(f"Backup created by {session.get('username', 'unknown')}")
        else:
            flash("Failed to create backup", "danger")
        return redirect(url_for('dashboard'))
    except Exception as e:
        logger.error(f"Error creating backup: {str(e)}")
        flash(f"Error creating backup: {str(e)}", "danger")
        return redirect(url_for('dashboard'))


# Real-time updates via WebSocket
@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection"""
    logger.info('Client connected')
    emit('status', {'message': 'Connected to attendance system'})


@socketio.on('request_stats')
def handle_stats_request():
    """Send real-time statistics"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%d-%m-%Y')
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE date1 = %s", (today,))
        today_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        emit('stats_update', {
            'today_attendance': today_count,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in stats request: {str(e)}")
        emit('error', {'message': str(e)})


if __name__ == '__main__':
    socketio.run(app, debug=Config.DEBUG, host=Config.HOST, port=Config.PORT, allow_unsafe_werkzeug=True)

