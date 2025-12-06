# 🎓 KITS-EDU-MINI - College ERP System

A comprehensive Educational Resource Planning (ERP) system designed for colleges and educational institutions. This web-based platform streamlines academic management with AI-powered features, attendance tracking, performance monitoring, and interactive learning tools.

## ✨ Features

### 👨‍🎓 Student Portal
- **Dashboard**: Personalized student dashboard with performance overview
- **Online Tests**: Take tests and quizzes with instant results
- **IQ Assessment**: Interactive IQ tests with performance tracking
- **AI Assistant**: Google Gemini-powered AI assistant for academic help
- **Attendance & Badges**: View attendance records and earn achievement badges
- **Live Classes**: Access scheduled live classes and recordings
- **Subject Materials**: Download study materials, videos, and documents
- **Results**: View test scores, exam results, and performance analytics

### 👨‍🏫 Teacher Portal
- **Dashboard**: Comprehensive teacher dashboard with student analytics
- **Student Management**: Add, track, and monitor student performance
- **Attendance Management**: Mark and manage student attendance
- **Test Upload**: Create and upload tests for students
- **Handwriting Verification**: AI-powered handwriting verification system
- **Model Training**: Train custom ML models for handwriting recognition
- **Badge Management**: Award badges to students for achievements
- **Live Class Scheduling**: Schedule and manage live classes
- **Subject Materials Upload**: Upload study materials and resources
- **Student Tracking**: Monitor individual student progress and performance

### 🔐 Admin Portal
- **User Management**: Manage students, teachers, and admin accounts
- **System Configuration**: Configure system settings and permissions
- **Portal Control**: Open/close upload portals and system features

## 🛠️ Technology Stack

### Backend
- **Framework**: Flask 2.0.1
- **Database**: SQLite3
- **Authentication**: bcrypt password hashing
- **AI/ML**: 
  - Google Generative AI (Gemini)
  - TensorFlow 2.8.0
  - OpenCV 4.5.3
  - scikit-learn 0.24.2

### Frontend
- **Templates**: Jinja2 (Flask templating)
- **Styling**: HTML5, CSS3, JavaScript

### Data Processing
- **Libraries**: 
  - NumPy 1.21.0
  - Pandas 1.3.0
  - Pillow 9.0.0

## 📋 Prerequisites

- Python 3.7 or higher
- pip (Python package manager)
- Google API Key (for AI features)

## 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sujith-2210/kits-edu.git
   cd kits-edu
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # On macOS/Linux
   source venv/bin/activate
   
   # On Windows
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   
   Create a `.env` file in the root directory:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your configuration:
   ```env
   FLASK_ENV=development
   SECRET_KEY=your-secret-key-here
   GOOGLE_API_KEY=your-google-api-key-here
   TF_ENABLE_ONEDNN_OPTS=0
   ```

5. **Initialize the database**
   
   The database will be automatically created on first run. The system creates:
   - `database/ems.db` - Main SQLite database
   - Default admin account (username: `admin`, password: `admin`)

## 🎯 Usage

1. **Start the application**
   ```bash
   python app.py
   ```

2. **Access the application**
   
   Open your browser and navigate to:
   ```
   http://localhost:5000
   ```

3. **Default Login Credentials**
   - **Admin**: 
     - Username: `admin`
     - Password: `admin`
   
   ⚠️ **Important**: Change the default admin password after first login!

4. **Create Users**
   - Login as admin
   - Navigate to user management
   - Add students and teachers with their credentials

## 📁 Project Structure

```
Kits-edu-mini/
├── app.py                  # Main Flask application
├── config.py              # Configuration settings
├── sql.py                 # Database helper functions
├── test.py                # Test utilities
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create from .env.example)
├── .env.example          # Example environment configuration
│
├── database/             # SQLite database storage
│   └── ems.db           # Main database file
│
├── templates/            # HTML templates
│   ├── base.html        # Base template
│   ├── index.html       # Landing page
│   ├── login.html       # Login page
│   ├── splash.html      # Splash screen
│   ├── admin/           # Admin templates
│   ├── student/         # Student portal templates
│   │   ├── dashboard.html
│   │   ├── tests.html
│   │   ├── iq_test.html
│   │   ├── ai_assistant.html
│   │   ├── attendance_badges.html
│   │   ├── live_classes.html
│   │   ├── subject_materials.html
│   │   └── results.html
│   └── teacher/         # Teacher portal templates
│       ├── dashboard.html
│       ├── add_student.html
│       ├── attendance.html
│       ├── badges.html
│       ├── handwriting_verification.html
│       ├── model_training.html
│       ├── track_students.html
│       ├── upload_test.html
│       ├── live_class_form.html
│       ├── subject_materials_upload.html
│       └── view_students.html
│
├── static/              # Static files (CSS, JS, images)
├── uploads/             # User uploaded files
├── Model/               # ML models storage
├── Result/              # Processing results
└── logs/                # Application logs
```

## 🗄️ Database Schema

The system uses SQLite with the following main tables:

- **login_credentials**: User authentication
- **student_test**: Test submissions and scores
- **student_exam**: Exam results
- **test_qa**: Test questions and answers
- **student_marks**: Student performance records
- **student_attendance**: Attendance tracking
- **student_badges**: Achievement badges
- **student_iq_test**: IQ test results
- **subject_materials**: Study materials
- **teacher_students**: Teacher-student relationships
- **live_classes**: Live class schedules
- **status**: System status flags

## 🤖 AI Features

### Google Gemini AI Assistant
- Provides intelligent responses to student queries
- Helps with homework and concept explanations
- Available 24/7 for academic support

### Handwriting Verification
- Uses TensorFlow and OpenCV
- Verifies student handwriting authenticity
- Helps prevent academic dishonesty

## 🔒 Security Features

- **Password Hashing**: bcrypt encryption for all passwords
- **Session Management**: Secure session handling with Flask
- **Role-Based Access**: Separate portals for admin, teacher, and student
- **File Upload Validation**: Secure file upload with size limits (16MB)
- **Environment Variables**: Sensitive data stored in .env files

## 📊 Performance Tracking

The system tracks:
- Student attendance percentage
- Test and exam scores
- Performance trends over time
- Badge achievements
- IQ test results

## 🧪 Testing

Run tests using:
```bash
pytest
```

## 📝 Logging

Application logs are stored in the `logs/` directory with:
- Rotating file handler (10MB max size)
- 5 backup files
- Detailed error tracking

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

## 👥 Authors

- **Your Name** - *Initial work*

## 🙏 Acknowledgments

- Google Generative AI for AI assistant capabilities
- Flask community for the excellent web framework
- TensorFlow team for ML capabilities

## 📞 Support

For support, please open an issue in the GitHub repository or contact the development team.

## 🔄 Version History

- **v1.0.0** - Initial release
  - Student portal with tests and AI assistant
  - Teacher portal with student management
  - Admin portal for system configuration
  - Attendance and badge system
  - Handwriting verification

---

**Note**: This is an educational project. Please ensure proper security measures are implemented before deploying to production.
