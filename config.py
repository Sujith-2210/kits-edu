import os
import datetime

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'kits-edu-secret-key'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload
    
    # Google Gemini AI configuration
    GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY')
    
    # Database configuration
    DATABASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database', 'ems.db')
    
    # Upload paths
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MODEL_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Model')
    RESULT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Result')
    
    # Environment configuration
    ENV = os.environ.get('FLASK_ENV') or 'development'
    DEBUG = ENV == 'development'
    
    # Security configuration
    SESSION_COOKIE_SECURE = ENV == 'production'
    PERMANENT_SESSION_LIFETIME = datetime.timedelta(days=1)
    
    # Error logging
    LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    LOG_FORMAT = '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    LOG_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 5
    
    # Create necessary directories
    @staticmethod
    def init_app():
        for folder in [
            os.path.dirname(Config.DATABASE_PATH),
            Config.UPLOAD_FOLDER,
            Config.MODEL_FOLDER,
            Config.RESULT_FOLDER,
            os.path.join(Config.RESULT_FOLDER, 'handwriting', 'matched', 'concepts'),
            os.path.join(Config.RESULT_FOLDER, 'handwriting', 'matched', 'students'),
            os.path.join(Config.RESULT_FOLDER, 'handwriting', 'mismatched'),
            Config.LOG_PATH
        ]:
            os.makedirs(folder, exist_ok=True)
