# Smart Attendance System - Advanced Version

## Quick Start

1. **Install Dependencies:**
   ```bash
   pip install -r requirements_advanced.txt
   ```

2. **Configure:**
   - Edit `config.py` and change `ADMIN_PASSWORD` from 'admin' to your secure password

3. **Run:**
   ```bash
   python app_advanced.py
   ```

4. **Access:**
   - Home: http://localhost:5000
   - Student Portal: http://localhost:5000/student_portal
   - Admin Login: http://localhost:5000/login (admin/admin - change password!)

## Features

- Face recognition attendance
- Student portal (public access)
- Advanced analytics
- Advanced search
- Automated reports
- Real-time updates
- Export to Excel/CSV
- REST API

## Requirements

- Python 3.7+
- MySQL/MariaDB
- Camera (for face recognition)

## Default Login

- Username: `admin`
- Password: `admin` (⚠️ CHANGE THIS in config.py!)
