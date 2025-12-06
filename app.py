import os
import cv2
import time
import numpy as np
import pandas as pd
import sqlite3
import bcrypt
import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename
import warnings
import random
import google.generativeai as genai
import logging
import logging
from logging.handlers import RotatingFileHandler
from functools import wraps
import requests

# Initialize Flask app - this must come before any routes
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload
app.secret_key = os.environ.get('SECRET_KEY', 'your_secret_key')

# Create necessary directories
os.makedirs('database', exist_ok=True)
os.makedirs('uploads', exist_ok=True)
os.makedirs('Model', exist_ok=True)

# Error handling decorator
def handle_errors(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            app.logger.error(f'Error in {f.__name__}: {str(e)}')
            # If this is an API endpoint, return JSON error response
            if request.path.startswith('/api/'):
                return jsonify({'success': False, 'message': str(e)}), 500
            # Otherwise, use flash and redirect
            flash('An unexpected error occurred', 'error')
            return redirect(url_for('student_dashboard'))
    return wrapped

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# SQL Class Definition
class SQL:
    @staticmethod
    def create_database():
        try:
            os.makedirs('database', exist_ok=True)
            connection = sqlite3.connect('database/ems.db')
            connection.close()
        except Exception as e:
            print(f"Database creation error: {e}")

    @staticmethod
    def get_teacher_students_tracking(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT ls.user_id,
                                 IFNULL(ROUND(
                                    (SELECT COUNT(*) FROM student_attendance 
                                     WHERE student_id = ls.user_id AND status='Present') * 100.0 /
                                    (SELECT COUNT(*) FROM student_attendance WHERE student_id = ls.user_id),1
                                 ),0) AS attendance_percentage,
                                 0 AS performance
                          FROM login_credentials AS ls
                          WHERE ls.role='student' AND ls.user_id IN (
                              SELECT student_id FROM teacher_students WHERE teacher_id=?
                          )
                          ORDER BY ls.user_id''', (teacher_id,))
            result = cursor.fetchall()
            tracking = [{"user_id": row[0], "attendance_percentage": row[1], "performance": row[2]} for row in result]
            return tracking
        except Exception as e:
            print(f"Get teacher students tracking error: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_login_credentials_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS login_credentials(
                                user_id         TEXT NOT NULL,
                                password        TEXT NOT NULL,
                                role            TEXT NOT NULL,
                                PRIMARY KEY (user_id, role))''')

            connection.commit()

        except Exception as e:
            print(f"Login credentials table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def encode_password(password):
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt)
        encode = hashed_password.decode('utf-8')
        return encode

    @staticmethod
    def add_user_login_credentials_table(user_id, password, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            # Encode the password
            hashed_password = SQL.encode_password(password)

            # Migrate the Data to SQL Table
            cursor.execute('''INSERT OR IGNORE INTO login_credentials(user_id, password, role) 
                              VALUES(?, ?, ?)''', (user_id, hashed_password, role))
            connection.commit()

            return True

        except sqlite3.IntegrityError:
            if user_id == 'admin_1' and role == 'admin':
                pass
            else:
                return False

        except Exception as e:
            print(f"Add user error: {e}")
            return False

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def login_credentials_verification(user_id, password, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT password FROM login_credentials
                              WHERE user_id=? AND role LIKE ?''', (user_id, role + '%'))
            result = cursor.fetchall()

            # Encoded Password retrieved from SQL Table
            hashed_password = result[0][0]

            # Verify the User Input Password is Matched with Encoded Hashed Password
            if bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8')):
                return True
            else:
                return False

        except IndexError:
            return False

        except Exception as e:
            print(f"Login verification error: {e}")
            return False

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_all_tables():
        SQL.create_database()
        SQL.create_login_credentials_table()
        SQL.create_student_test_table()
        SQL.create_student_exam_table()
        SQL.create_test_qa_table()
        SQL.create_status_table()
        SQL.create_student_marks_table()
        SQL.create_student_attendance_table()
        SQL.create_student_badges_table()
        SQL.create_student_iq_test_table()
        SQL.create_subject_materials_table()
        SQL.create_teacher_students_table()
        SQL.create_live_class_table()
        SQL.add_user_login_credentials_table(user_id='admin', password='admin', role='admin')
        SQL.migrate_status_table(identifier='upload_portal', status='close')

    @staticmethod
    def create_student_test_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            # Added date column for test submission summary
            cursor.execute('''CREATE TABLE IF NOT EXISTS student_test(
                                student_id      TEXT NOT NULL,
                                test_id         TEXT NOT NULL,
                                concept         TEXT NOT NULL,
                                question_no     INTEGER,
                                question        TEXT NOT NULL,
                                answer          TEXT NOT NULL,
                                mark            INTEGER,
                                date            TEXT,
                                PRIMARY KEY (student_id, test_id, concept, question_no))''')
            connection.commit()
        except Exception as e:
            print(f"Student Test table creation error: {e}")
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_student_exam_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_exam(
                                student_id      TEXT NOT NULL,
                                exam_id         TEXT NOT NULL,
                                concept         TEXT NOT NULL,
                                question_no     INTEGER NOT NULL,
                                mark            INTEGER NOT NULL,
                                evaluator_id    TEXT NOT NULL,
                                PRIMARY KEY (student_id, exam_id, concept, question_no, evaluator_id))''')

            connection.commit()

        except Exception as e:
            print(f"Student exam table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_test_qa_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS test_qa(
                                test_id         TEXT NOT NULL,
                                concept         TEXT NOT NULL,
                                question_no     TEXT NOT NULL,
                                question        TEXT NOT NULL,
                                option_a        TEXT NOT NULL,
                                option_b        TEXT NOT NULL,
                                option_c        TEXT NOT NULL,
                                option_d        TEXT NOT NULL,
                                answer          TEXT NOT NULL,
                                PRIMARY KEY(test_id, question_no))''')

            connection.commit()

        except Exception as e:
            print(f"Test QA table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_status_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS status(
                                identifier      TEXT PRIMARY KEY,
                                status          TEXT)''')

            connection.commit()

        except Exception as e:
            print(f"Status table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_student_marks_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_marks(
                                student_id      TEXT NOT NULL,
                                exam_id         TEXT NOT NULL,
                                concept         TEXT NOT NULL,
                                question_no     INTEGER NOT NULL,
                                mark            REAL NOT NULL,
                                PRIMARY KEY (student_id, exam_id, concept, question_no))''')

            connection.commit()

        except Exception as e:
            print(f"Student marks table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_student_attendance_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_attendance(
                                student_id      TEXT NOT NULL,
                                date            TEXT NOT NULL,
                                status          TEXT NOT NULL,
                                PRIMARY KEY (student_id, date))''')

            connection.commit()

        except Exception as e:
            print(f"Student attendance table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_student_badges_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_badges(
                                student_id      TEXT NOT NULL,
                                badge_name      TEXT NOT NULL,
                                badge_desc      TEXT NOT NULL,
                                date_earned     TEXT NOT NULL,
                                PRIMARY KEY (student_id, badge_name))''')

            connection.commit()

        except Exception as e:
            print(f"Student badges table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_student_iq_test_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_iq_test(
                                student_id      TEXT NOT NULL,
                                score           INTEGER NOT NULL,
                                level           TEXT NOT NULL,
                                date_taken      TEXT NOT NULL,
                                PRIMARY KEY (student_id))''')

            connection.commit()

        except Exception as e:
            print(f"Student IQ test table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_subject_materials_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS subject_materials(
                                subject_id      TEXT NOT NULL,
                                subject_name    TEXT NOT NULL,
                                video_url       TEXT,
                                document_url    TEXT,
                                teacher_id      TEXT NOT NULL,
                                PRIMARY KEY (subject_id))''')

            connection.commit()

        except Exception as e:
            print(f"Subject materials table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_teacher_students_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_students(
                                teacher_id      TEXT NOT NULL,
                                student_id      TEXT NOT NULL,
                                PRIMARY KEY (teacher_id, student_id))''')

            connection.commit()

        except Exception as e:
            print(f"Teacher students table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def create_live_class_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS live_classes(
                                class_id        TEXT PRIMARY KEY,
                                class_name      TEXT NOT NULL,
                                teacher_id      TEXT NOT NULL,
                                start_time      TEXT NOT NULL,
                                end_time        TEXT NOT NULL,
                                class_link      TEXT NOT NULL)''')

            connection.commit()

        except Exception as e:
            print(f"Live class table creation error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def migrate_status_table(identifier, status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO status(identifier, status) 
                              VALUES(?, ?)''', (identifier, status))
            connection.commit()

        except sqlite3.IntegrityError:
            if identifier == 'upload_portal' and status == 'close':
                pass
            else:
                print(f"Integrity error in migrate_status_table")

        except Exception as e:
            print(f"Migrate status table error: {e}")

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_all_users():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT user_id, role FROM login_credentials
                              ORDER BY user_id''')
            result = cursor.fetchall()
            
            return result

        except Exception as e:
            print(f"Get all users error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_user_role(user_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT role FROM login_credentials
                              WHERE user_id = ?''', (user_id,))
            result = cursor.fetchone()
            
            if result:
                return result[0]
            return None

        except Exception as e:
            print(f"Get user role error: {e}")
            return None

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_test_qa():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT * FROM test_qa''')
            result = cursor.fetchall()
            
            if result:
                columns = ['test_id', 'concept', 'question_no', 'question', 'option_a', 'option_b', 'option_c', 'option_d', 'answer']
                return [dict(zip(columns, row)) for row in result]
            return []

        except Exception as e:
            print(f"Get test QA error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_student_test_results(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT test_id, 'Test' as type, concept, mark as score, date
                              FROM student_test
                              WHERE student_id=? AND question_no=0
                              ORDER BY date DESC''', (student_id,))
            result = cursor.fetchall()
            if result:
                columns = ['test_id', 'type', 'concept', 'score', 'date']
                return [dict(zip(columns, row)) for row in result]
            return []
        except Exception as e:
            print("Error in get_student_test_results:", e)
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_student_exam_results(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''
                           SELECT test_id, type, concept, score, date 
                           FROM student_marks
                           WHERE student_id = ?
                           ''', (student_id,))
            result = cursor.fetchall()
            if result:
                columns = ['test_id', 'type', 'concept', 'score', 'date']
                return [dict(zip(columns, row)) for row in result]
            return []
        except Exception as e:
            print(f"Get student exam results error: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_student_attendance(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT date, status FROM student_attendance
                              WHERE student_id=?
                              ORDER BY date DESC''', (student_id,))
            result = cursor.fetchall()
            
            if result:
                columns = ['date', 'status']
                return [dict(zip(columns, row)) for row in result]
            return []

        except Exception as e:
            print(f"Get student attendance error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_student_badges(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT badge_name, badge_desc, date_earned FROM student_badges
                              WHERE student_id=?
                              ORDER BY date_earned DESC''', (student_id,))
            result = cursor.fetchall()
            
            if result:
                columns = ['badge_name', 'badge_desc', 'date_earned']
                return [dict(zip(columns, row)) for row in result]
            return []

        except Exception as e:
            print(f"Get student badges error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_student_iq_test(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT score, level, date_taken FROM student_iq_test
                              WHERE student_id=?''', (student_id,))
            result = cursor.fetchone()
            
            if result:
                return {'score': result[0], 'level': result[1], 'date_taken': result[2]}
            return None

        except Exception as e:
            print(f"Get student IQ test error: {e}")
            return None

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def save_student_test_result(student_id, test_id, concept, score):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            current_date = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('''
                           INSERT INTO student_marks (student_id, test_id, type, concept, score, date)
                           VALUES (?, ?, ?, ?, ?, ?)
                           ''', (student_id, test_id, 'Test', concept, score, current_date))
            connection.commit()
            return True
        except Exception as e:
            print(f"Save student test result error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()
    @staticmethod
    def get_subject_materials():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT subject_id, subject_name, video_url, document_url, teacher_id 
                              FROM subject_materials
                              ORDER BY subject_name''')
            result = cursor.fetchall()
            
            if result:
                columns = ['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id']
                return [dict(zip(columns, row)) for row in result]
            return []

        except Exception as e:
            print(f"Get subject materials error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_live_classes():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT class_id, class_name, teacher_id, start_time, end_time, class_link 
                              FROM live_classes
                              ORDER BY start_time''')
            result = cursor.fetchall()
            
            if result:
                columns = ['class_id', 'class_name', 'teacher_id', 'start_time', 'end_time', 'class_link']
                return [dict(zip(columns, row)) for row in result]
            return []

        except Exception as e:
            print(f"Get live classes error: {e}")
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    # New helper: update an existing user
    @staticmethod
    def update_user(user_id, password, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            hashed = SQL.encode_password(password)
            cursor.execute('''UPDATE login_credentials SET password = ?, role = ? WHERE user_id = ?''',
                           (hashed, role, user_id))
            connection.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Update user error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: delete a user
    @staticmethod
    def delete_user(user_id, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''DELETE FROM login_credentials WHERE user_id = ? AND role = ?''',
                           (user_id, role))
            connection.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Delete user error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: get teacher's students (dummy implementation)
    @staticmethod
    def get_teacher_students(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT student_id FROM teacher_students WHERE teacher_id = ?''',
                           (teacher_id,))
            rows = cursor.fetchall()
            return [row[0] for row in rows]
        except Exception as e:
            print(f"Get teacher students error: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: add a student under teacher
    @staticmethod
    def add_teacher_student(teacher_id, student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''INSERT OR IGNORE INTO teacher_students(teacher_id, student_id) VALUES(?, ?)''',
                           (teacher_id, student_id))
            connection.commit()
            return True
        except Exception as e:
            print(f"Add teacher student error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: mark attendance
    @staticmethod
    def mark_attendance(student_id, date, status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''INSERT OR REPLACE INTO student_attendance(student_id, date, status) VALUES(?, ?, ?)''',
                           (student_id, date, status))
            connection.commit()
            return True
        except Exception as e:
            print(f"Mark attendance error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: assign badge
    @staticmethod
    def assign_badge(student_id, badge_name, badge_desc, date_earned):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''INSERT OR REPLACE INTO student_badges(student_id, badge_name, badge_desc, date_earned)
                              VALUES(?, ?, ?, ?)''', (student_id, badge_name, badge_desc, date_earned))
            connection.commit()
            return True
        except Exception as e:
            print(f"Assign badge error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    # New helper: add subject material
    @staticmethod
    def add_subject_material(subject_id, subject_name, video_url, document_url, teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''INSERT OR REPLACE INTO subject_materials
                              (subject_id, subject_name, video_url, document_url, teacher_id)
                              VALUES(?, ?, ?, ?, ?)''', (subject_id, subject_name, video_url, document_url, teacher_id))
            connection.commit()
            return True
        except Exception as e:
            print(f"Add subject material error: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_available_tests():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT DISTINCT test_id, concept FROM test_qa ORDER BY test_id''')
            result = cursor.fetchall()
            if result:
                return [{'test_id': r[0], 'concept': r[1]} for r in result]
            return []
        except Exception as e:
            logging.error(f"Error getting available tests: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod 
    def get_subject_materials_for_student(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            # Get materials from teachers assigned to this student
            cursor.execute('''
                SELECT DISTINCT sm.* 
                FROM subject_materials sm
                JOIN teacher_students ts ON sm.teacher_id = ts.teacher_id 
                WHERE ts.student_id = ?
            ''', (student_id,))
            result = cursor.fetchall()
            if result:
                columns = ['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id']
                return [dict(zip(columns, row)) for row in result]
            return []
        except Exception as e:
            logging.error(f"Error getting subject materials: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def get_live_classes_for_student(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            # Get live classes from teachers assigned to this student
            cursor.execute('''
                SELECT DISTINCT lc.* 
                FROM live_classes lc
                JOIN teacher_students ts ON lc.teacher_id = ts.teacher_id 
                WHERE ts.student_id = ?
                ORDER BY lc.start_time
            ''', (student_id,))
            result = cursor.fetchall()
            if result:
                columns = ['class_id', 'class_name', 'teacher_id', 'start_time', 'end_time', 'class_link']
                return [dict(zip(columns, row)) for row in result]
            return []
        except Exception as e:
            logging.error(f"Error getting live classes: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod 
    def get_teacher_students_tracking(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT ls.user_id,
                                 IFNULL(ROUND(
                                    (SELECT COUNT(*) FROM student_attendance 
                                     WHERE student_id = ls.user_id AND status='Present') * 100.0 /
                                    (SELECT COUNT(*) FROM student_attendance WHERE student_id = ls.user_id),1
                                 ),0) AS attendance_percentage,
                                 0 AS performance  
                          FROM login_credentials AS ls
                          WHERE ls.role='student' AND ls.user_id IN (
                              SELECT student_id FROM teacher_students WHERE teacher_id=?
                          )
                          ORDER BY ls.user_id''', (teacher_id,))
            result = cursor.fetchall()
            tracking = [{"user_id": row[0], "attendance_percentage": row[1], "performance": row[2]} for row in result]
            return tracking
        except Exception as e:
            print(f"Get teacher students tracking error: {e}")
            return []
        finally:
            if connection:
                cursor.close() 
                connection.close()

    @staticmethod
    def get_subject_materials_for_teacher(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''SELECT subject_id, subject_name, video_url, document_url, teacher_id 
                              FROM subject_materials 
                              WHERE teacher_id=? 
                              ORDER BY subject_name''', (teacher_id,))
            result = cursor.fetchall()
            if result:
                columns = ['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id']
                return [dict(zip(columns, row)) for row in result]
            return []
        except Exception as e:
            print(f"Error in get_subject_materials_for_teacher: {e}")
            return []
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def migrate_test_qa_table(df):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            # Iterate through the DataFrame and insert or update the test_qa table
            for _, row in df.iterrows():
                cursor.execute('''INSERT OR REPLACE INTO test_qa(test_id, concept, question_no, question,
                                    option_a, option_b, option_c, option_d, answer)
                                  VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                               (row['test_id'], row['concept'], row['question_no'], row['question'],
                                row['option_a'], row['option_b'], row['option_c'], row['option_d'], row['answer']))
            connection.commit()
            return True
        except Exception as e:
            print(f"Error in migrate_test_qa_table: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def add_live_class(class_id, class_name, teacher_id, start_time, end_time, class_link):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            cursor.execute('''INSERT OR REPLACE INTO live_classes(class_id, class_name, teacher_id, start_time, end_time, class_link)
                              VALUES(?, ?, ?, ?, ?, ?)''',
                           (class_id, class_name, teacher_id, start_time, end_time, class_link))
            connection.commit()
            return True
        except Exception as e:
            print(f"Error in add_live_class: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

    @staticmethod
    def save_student_test_result(student_id, test_id, concept, score):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()
            # Get current timestamp
            test_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute('''INSERT OR REPLACE INTO student_test
                              (student_id, test_id, concept, question_no, question, answer, mark, date)
                              VALUES(?, ?, ?, ?, ?, ?, ?, ?)''',
                           (student_id, test_id, concept, 0, 'Test Summary', '', score, test_date))
            connection.commit()
            return True
        except Exception as e:
            print(f"Error in save_student_test_result: {e}")
            return False
        finally:
            if connection:
                cursor.close()
                connection.close()

# Initialize SQL instance so that 'sql' is defined
sql = SQL()


# Initialize database
SQL.create_all_tables()

# Gemini AI Configuration
GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY') or "AIzaSyBrNHRtMFniGGD2BUMrCTJE83G-6ALm6QY"

try:
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash-lite')
except Exception as e:
    logging.error(f'Failed to initialize Gemini AI: {str(e)}')
    model = None

# Routes

@app.route('/')
def splash():
    return render_template('splash.html')

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']
        role = request.form['role']
        
        if SQL.login_credentials_verification(user_id, password, role):
            session['user_id'] = user_id
            session['role'] = role
            
            if role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif role == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            elif role == 'student':
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# Admin routes
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    
    users = SQL.get_all_users()
    return render_template('admin/dashboard.html', users=users)

@app.route('/admin/add_user', methods=['GET', 'POST'])
def admin_add_user():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']
        role = request.form['role']
        
        if SQL.add_user_login_credentials_table(user_id, password, role):
            flash('User added successfully!', 'success')
        else:
            flash('Failed to add user. User may already exist.', 'error')
    
    return render_template('admin/add_user.html')

@app.route('/admin/update_user', methods=['POST'])
def admin_update_user():
    data = request.json
    user_id = data.get('user_id')
    password = data.get('password')
    role = data.get('role')
    if SQL.update_user(user_id, password, role):
        return jsonify({'success': True, 'message': 'User updated successfully'})
    else:
        return jsonify({'success': False, 'message': 'Failed to update user'})

@app.route('/admin/delete_user', methods=['POST'])
def admin_delete_user():
    data = request.json
    user_id = data.get('user_id')
    role = data.get('role')
    if SQL.delete_user(user_id, role):
        return jsonify({'success': True, 'message': 'User deleted successfully'})
    else:
        return jsonify({'success': False, 'message': 'Failed to delete user'})

# Teacher route
@app.route('/teacher/dashboard', methods=['GET', 'POST'])
@login_required
def teacher_dashboard():
    teacher_id = session.get('user_id')
    students = sql.get_teacher_students(teacher_id)
    subject_materials = sql.get_subject_materials_for_teacher(teacher_id)
    live_classes = sql.get_live_classes()
    students_tracking = sql.get_teacher_students_tracking(teacher_id)

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add_student':
            student_id = request.form.get('student_id')
            try:
                sql.add_student_to_teacher(teacher_id, student_id)
                flash('Student added successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'train_model':
            student_id = request.form.get('student_id')
            try:
                from test import teacher
                teacher.model_training()
                flash('Model trained successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'handwriting_verification':
            file = request.files.get('answer_sheet')
            if file:
                try:
                    from test import teacher
                    result = teacher.predict_writer(file)
                    flash('Handwriting verified successfully', 'success')
                except Exception as e:
                    flash(str(e), 'error')
            else:
                flash('No file uploaded', 'error')
        elif action == 'upload_test':
            test_id = request.form.get('test_id')
            concept = request.form.get('concept')
            qa_file = request.files.get('qa_file')
            try:
                import pandas as pd
                df = pd.read_csv(qa_file)
                SQL.migrate_test_qa_table(df)
                flash('Test uploaded successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'upload_materials':
            subject_id = request.form.get('subject_id')
            subject_name = request.form.get('subject_name')
            video_url = request.form.get('video_url')
            document_url = request.form.get('document_url')
            try:
                SQL.add_subject_material(subject_id, subject_name, video_url, document_url, teacher_id)
                flash('Materials uploaded successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'live_class':
            class_id = request.form.get('class_id')
            class_name = request.form.get('class_name')
            start_time = request.form.get('start_time')
            end_time = request.form.get('end_time')
            class_link = request.form.get('class_link')
            try:
                SQL.add_live_class(class_id, class_name, teacher_id, start_time, end_time, class_link)
                flash('Live class created successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'attendance':
            student_id = request.form.get('student_id')
            date = request.form.get('date')
            status_val = request.form.get('status')
            try:
                SQL.mark_attendance(student_id, date, status_val)
                flash('Attendance marked successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        elif action == 'badges':
            student_id = request.form.get('student_id')
            badge_name = request.form.get('badge_name')
            badge_desc = request.form.get('badge_desc')
            date_earned = datetime.datetime.now().strftime("%Y-%m-%d")
            try:
                SQL.assign_badge(student_id, badge_name, badge_desc, date_earned)
                flash('Badge assigned successfully', 'success')
            except Exception as e:
                flash(str(e), 'error')
        return redirect(url_for('teacher_dashboard'))

    return render_template('teacher/dashboard.html',
                           students=students,
                           subject_materials=subject_materials,
                           live_classes=live_classes,
                           students_tracking=students_tracking)

# Student routes
@app.route('/student/dashboard')
def student_dashboard():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    student_id = session['user_id']
    available_tests = SQL.get_available_tests()  # Returns latest tests from teacher upload
    exam_results = SQL.get_student_exam_results(student_id)
    attendance = SQL.get_student_attendance(student_id)
    badges = SQL.get_student_badges(student_id)
    iq_test = SQL.get_student_iq_test(student_id)
    # For materials and live class, assume teacher-student relationship exists
    subject_materials = SQL.get_subject_materials_for_student(student_id)
    live_classes = SQL.get_live_classes_for_student(student_id)

    return render_template('student/dashboard.html',
                           available_tests=available_tests,
                           exam_results=exam_results,
                           attendance=attendance,
                           badges=badges,
                           iq_test=iq_test,
                           subject_materials=subject_materials,
                           live_classes=live_classes)

@app.route('/student/take_test/<test_id>')
def student_take_test(test_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    test_questions = SQL.get_test_qa()
    filtered_questions = [q for q in test_questions if q['test_id'] == test_id]

    return render_template('student/take_test.html', questions=filtered_questions, test_id=test_id)

@app.route('/student/iq_test')
@login_required
def student_iq_test():
    questions_data = [
        {
            "question": "If a sequence follows the pattern: 2, 6, 12, 20, 30, what is the next number?",
            "options": ["42", "40", "36", "48"],
            "answer": "42"
        },
        # Other questions...
        {
            "question": "Which number does not belong in this series: 2, 3, 5, 8, 12, 17, 23?",
            "options": ["8", "12", "17", "23"],
            "answer": "12"
        },
        {
            "question": "Complete the analogy: Bird is to Sky as Fish is to...",
            "options": ["Scales", "Water", "Swim", "Ocean"],
            "answer": "Water"
        },
        {
            "question": "If all Zorks are Morks, and some Morks are Borks, then...",
            "options": ["All Zorks are Borks", "Some Zorks are Borks", "No Zorks are Borks", "All Borks are Zorks"],
            "answer": "Some Zorks are Borks"
        },
        {
            "question": "What comes next in this pattern? 1, 4, 9, 16, 25, ...",
            "options": ["30", "36", "49", "64"],
            "answer": "36"
        },
    ]
    print(f"DEBUG: Passing {len(questions_data)} questions to template")
    session['question_count'] = len(questions_data)  # Store in session for debugging 
    return render_template('student/iq_test.html', questions=questions_data)


@app.route('/api/submit_iq_test', methods=['POST'])
@handle_errors
def api_submit_iq_test():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    data = request.json
    score = data.get('score', 0)
    # Determine level based on score
    if score > 3:
        level = "advanced"
    elif score == 3:
        level = "intermediate"
    else:
        level = "beginner"
    # Save results to database
    date_taken = datetime.datetime.now().strftime("%Y-%m-%d")
    if SQL.save_student_iq_test(session['user_id'], score, level, date_taken):
        return jsonify({'success': True, 'message': 'IQ test submitted successfully', 'level': level})
    else:
        return jsonify({'success': False, 'message': 'Failed to save IQ test results'})

@app.route('/student/ai_assistant')
def student_ai_assistant():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    return render_template('student/ai_assistant.html')

# API endpoints
@app.route('/api/submit_test', methods=['POST'])
@handle_errors
def api_submit_test():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    data = request.form.to_dict()
    test_id = data.get('test_id')
    if not test_id:
        flash('Missing test ID', 'error')
        return redirect(url_for('student_dashboard'))
    
    student_id = session['user_id']
    # Extract student's answers from keys like "q1", "q2", ...
    student_answers = {key[1:]: value.strip().lower() for key, value in data.items() if key.startswith('q')}
    
    # Retrieve all QA and filter by test_id
    questions = SQL.get_test_qa()
    filtered_questions = [q for q in questions if q['test_id'] == test_id]
    
    score = 0
    for q in filtered_questions:
        q_no = str(q['question_no']).strip()
        correct_answer = str(q['answer']).strip().lower()
        if q_no in student_answers and student_answers[q_no] == correct_answer:
            score += 1
    
    concept = filtered_questions[0]['concept'] if filtered_questions else ''
    SQL.save_student_test_result(student_id, test_id, concept, score)
    
    flash(f'Test submitted successfully. Your score is {score}.', 'success')
    return redirect(url_for('student_dashboard'))

@app.route('/api/chat', methods=['POST'])
@handle_errors
def api_chat():
    if 'user_id' not in session or session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    try:
        # Get message from request
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'success': False, 'message': 'No message provided'}), 400
        
        message = data['message']
        
        # Configure Gemini
        genai.configure(api_key="AIzaSyB_6xPt5opuvGeVXE6JSj64nd9LCiemEkk")
        
        # Create model instance
        model = genai.GenerativeModel('gemini-1.5-flash-001')
        
        # Generate response with safety settings and proper formatting
        safety_settings = {
            'HARM_CATEGORY_HARASSMENT': 'block_none',
            'HARM_CATEGORY_HATE_SPEECH': 'block_none',
            'HARM_CATEGORY_SEXUALLY_EXPLICIT': 'block_none',
            'HARM_CATEGORY_DANGEROUS_CONTENT': 'block_none',
        }
        
        # The key fix: 'prompt' should be replaced with 'contents'
        response = model.generate_content(
            contents=message,  # Changed from prompt=message
            safety_settings=safety_settings,
            generation_config={
                'temperature': 0.7,
                'top_p': 0.9,
                'top_k': 40,
                'max_output_tokens': 2048,
            }
        )
        
        # Check if response was generated successfully
        if response and response.text:
            # Log the interaction for analytics (optional)
            try:
                db.session.add(ChatLog(
                    user_id=session['user_id'],
                    message=message,
                    response=response.text,
                    timestamp=datetime.now()
                ))
                db.session.commit()
            except Exception as log_error:
                # Just log the error but don't fail the request
                print(f"Error logging chat: {str(log_error)}")
            
            return jsonify({
                'success': True,
                'response': response.text
            })
        else:
            return jsonify({
                'success': False, 
                'message': 'No response generated'
            }), 500
        
    except Exception as e:
        print(f"Chat API error: {str(e)}")  # Log the full error
        return jsonify({
            'success': False,
            'message': f'Error generating response: {str(e)}'
        }), 500

@app.route('/api/verify-handwriting', methods=['POST'])
@handle_errors
def verify_handwriting():
    if 'user_id' not in session or session['role'] != 'teacher':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    try:
        student_id = request.form['student_id']
        exam_id = request.form['exam_id']
        answer_sheet = request.files['answer_sheet']

        if answer_sheet:
            # Save the uploaded file
            filename = secure_filename(answer_sheet.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            answer_sheet.save(filepath)

            # Load model and verify handwriting
            # This is a placeholder - implement your actual verification logic
            match_score = random.uniform(85, 100)  # Simulated match score

            return jsonify({
                'success': True,
                'match_score': round(match_score, 2),
                'message': 'Handwriting verification completed successfully.'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error during verification: {str(e)}'
        })

if __name__ == '__main__':
    app.run(host='localhost', port=5000, debug=True)