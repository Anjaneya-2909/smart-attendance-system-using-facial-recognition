# Smart Attendance System - Advanced Version

A comprehensive face recognition-based attendance management system with advanced features.

## 🚀 Quick Start

1. **Install Dependencies:**
   ```bash
   pip install -r requirements_advanced.txt
   ```

2. **Configure:**
   - Edit `config.py` and change `ADMIN_PASSWORD` from 'admin' to your secure password
   - Update database credentials if needed

3. **Setup Database:**
   - Import `database.sql` into MySQL
   - Ensure database `smart_attendance` exists

4. **Run:**
   ```bash
   python app_advanced.py
   ```

5. **Access:**
   - Home: http://localhost:5000
   - Student Portal: http://localhost:5000/student_portal
   - Admin Login: http://localhost:5000/login

## ✨ Features

### Core Features
- ✅ Face recognition attendance marking
- ✅ Student registration with face capture
- ✅ Model training
- ✅ Attendance reports and viewing
- ✅ Marks management

### Advanced Features
- ✅ **Student Portal** - Public self-service attendance lookup
- ✅ **Advanced Analytics** - Charts, trends, and insights
- ✅ **Advanced Search** - Multi-filter search capabilities
- ✅ **Automated Reports** - Low attendance alerts, absent students
- ✅ **Real-Time Updates** - WebSocket-based live statistics
- ✅ **Export Functionality** - Excel and CSV export
- ✅ **REST API** - Mobile/remote access endpoints
- ✅ **Attendance Percentage** - Automatic calculation

### Production Features
- ✅ Safe database connections with retry logic
- ✅ Input validation on all routes
- ✅ Rate limiting on API endpoints
- ✅ Enhanced security with session management
- ✅ Comprehensive error handling
- ✅ Backup functionality

## 📋 Requirements

- Python 3.7+
- MySQL/MariaDB
- Camera (for face recognition)
- Web browser

## 🔧 Configuration

Edit `config.py` to configure:
- Database connection settings
- Admin credentials (⚠️ **CHANGE DEFAULT PASSWORD!**)
- Face recognition settings
- SMS API (optional)
- Email settings (optional)

## 📱 API Endpoints

- `GET /api/health` - Health check
- `GET /api/students` - Get all students (auth required)
- `GET /api/attendance/<roll_number>` - Get student attendance (auth required)
- `GET /api/attendance/stats` - Get statistics (auth required)
- `POST /api/attendance/mark` - Mark attendance via API (auth required)

## 🎯 Usage

### For Students:
1. Visit `/student_portal`
2. Enter roll number
3. View attendance and percentage

### For Admins:
1. Login at `/login` (default: admin/admin)
2. Add students → Train model → Mark attendance
3. View reports, analytics, and manage data

## 📁 Project Structure

```
├── app_advanced.py          # Main application (USE THIS)
├── app.py                   # Original version (backup)
├── config.py                # Configuration
├── utils.py                 # Utility functions
├── api.py                   # REST API endpoints
├── export_utils.py          # Export functionality
├── enhancements.py          # Validation & helpers
├── requirements_advanced.txt # Dependencies
├── templates/               # HTML templates
├── static/                  # CSS, JS, images
├── Haarcascade/            # Face detection model
└── database.sql            # Database schema
```

## 🔐 Security Notes

- ⚠️ **Change default admin password** in `config.py` before production
- Use environment variables for sensitive data
- Enable HTTPS in production
- Regular backups recommended

## 🐛 Troubleshooting

### Database Connection Issues
- Ensure MySQL is running
- Verify credentials in `config.py`
- Check database exists

### Camera Not Working
- Check camera permissions
- Verify camera is connected
- Try different camera index

### Import Errors
- Install all dependencies: `pip install -r requirements_advanced.txt`
- Check Python version (3.7+)

## 📝 License

This project is open source and available for educational purposes.

## 👤 Author

Devesh T

## 🔗 Repository

https://github.com/devesht0226/Smart-Attendence-System-based-On-Facial-Recognition-Using-Deep-Learning

---

**Version**: Advanced  
**Status**: ✅ Production Ready  
**Last Updated**: 2024
