import os
import cv2
import time
import numpy as np
import pandas as pd
import sqlite3
import bcrypt
import streamlit as st
from streamlit_option_menu import option_menu
from streamlit_extras.add_vertical_space import add_vertical_space
from dotenv import load_dotenv
from PIL import Image
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models
from tensorflow.keras.models import load_model
import warnings
import google.generativeai as genai
import random
import requests
import json

warnings.filterwarnings('ignore')
load_dotenv()


def streamlit_config():
    # page configuration
    st.set_page_config(page_title='Educational Content Management by KITS-EDU', page_icon='book', layout="wide")

    # page header transparent color
    page_background_color = """
    <style>
    [data-testid="stHeader"] {
        background: rgba(0,0,0,0);
    }
    </style>
    """
    st.markdown(page_background_color, unsafe_allow_html=True)

    # title and position
    st.markdown(f'<h1 style="text-align: center;">EDUCATIONAL MANAGEMENT SYSTEM</h1>', unsafe_allow_html=True)
    add_vertical_space(4)

    # Check if the video has been played
    if 'video_played' not in st.session_state:
        st.session_state.video_played = False

    # Display the animation video if it hasn't been played
    if not st.session_state.video_played:
        st.video('kits_edu_animation.mp4')
        time.sleep(5)  # Add a delay to show the video for 5 seconds
        st.session_state.video_played = True

    # Display the logo
    st.image('kits-edu.png', width=150)


class sql:

    def create_database():
        try:
            # Create database directory if it doesn't exist
            os.makedirs('database', exist_ok=True)
            
            # Connect to SQLite database (creates it if it doesn't exist)
            connection = sqlite3.connect('database/ems.db')
            connection.close()
            
        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def encode_password(password):
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt)
        encode = hashed_password.decode('utf-8')
        return encode


    def add_user_login_credentials_table(user_id, password, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            # Encode the password
            hashed_password = sql.encode_password(password)

            # Migrate the Data to SQL Table
            cursor.execute('''INSERT OR IGNORE INTO login_credentials(user_id, password, role) 
                              VALUES(?, ?, ?)''', (user_id, hashed_password, role))
            connection.commit()

            if user_id != 'admin_1' and role != 'admin':
                st.markdown(f'<h5 style="color: green;">New User Added Successfully</h5>', unsafe_allow_html=True)
                # Trigger a rerun to Refresh the Page
                st.rerun()

        except sqlite3.IntegrityError:
            if user_id == 'admin' and role == 'admin':
                pass
            else:
                add_vertical_space(2)
                st.markdown(f'<h5 style="text-position:center;color:orange;">User already exists</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def add_multiple_user_login_credentials_table(df):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            for _, row in df.iterrows():
                cursor.execute('''INSERT OR IGNORE INTO login_credentials(user_id, password, role) 
                                  VALUES(?, ?, ?)''', (row['user_id'], row['password'], row['role']))
            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def update_user_login_credentials_table(user_id, password, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            # Encode the password
            hashed_password = sql.encode_password(password)

            # Migrate the Data to SQL Table
            cursor.execute('''UPDATE login_credentials
                              SET password=?, role=?
                              WHERE user_id=?''', (hashed_password, role, user_id))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">User Details Updated Successfully</h5>', unsafe_allow_html=True)
            # Trigger a rerun to Refresh the Page
            st.rerun()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def delete_user_login_credentials_table(user_id, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''DELETE FROM login_credentials
                              WHERE user_id=? AND role=?''', (user_id, role))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">User Details Deleted Successfully</h5>', unsafe_allow_html=True)
            # Trigger a rerun to Refresh the Page
            st.rerun()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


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
                with st.spinner('Logging in...'):
                    time.sleep(2)
                    st.markdown(f'<h5 style="color: green;">LogIn Successfully</h5>', unsafe_allow_html=True)
                return 'LogIn Successfully'

            else:
                st.markdown(f'<h5 style="color: orange;">Password is incorrect</h5>', unsafe_allow_html=True)
                return 'Password is incorrect'

        except IndexError:
            st.markdown(f'<h5 style="color: orange;">User ID or Password is incorrect</h5>', unsafe_allow_html=True)
            return 'User Id or Password is incorrect'

        except Exception as e:
            st.markdown(f'<h5 style="color: orange;">Error: {e}</h5>', unsafe_allow_html=True)
            return e

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def migrate_test_qa_table(df):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            for _, row in df.iterrows():
                cursor.execute('''INSERT OR REPLACE INTO test_qa(test_id, concept, question_no, question, 
                                                      option_a, option_b, option_c, option_d, answer) 
                                  VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                               (row['test_id'], row['concept'], row['question_no'], row['question'], 
                                row['option_a'], row['option_b'], row['option_c'], row['option_d'], row['answer']))
            connection.commit()

            add_vertical_space(2)
            st.markdown(f'<h5 style="text-align:center; color:green;">Test QA Added Successfully</h5>',
                        unsafe_allow_html=True)

        except Exception as e:
            st.markdown(f'<h5 style="color: orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            if connection:
                cursor.close()
                connection.close()


    def create_student_test_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS student_test(
                                student_id      TEXT NOT NULL,
                                test_id         TEXT NOT NULL,
                                concept         TEXT NOT NULL,
                                question_no     INTEGER,
                                question        TEXT NOT NULL,
                                answer          TEXT NOT NULL,
                                mark            INTEGER,
                                PRIMARY KEY (student_id, test_id, concept, question_no))''')

            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def migrate_student_test_table(df):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            for _, row in df.iterrows():
                cursor.execute('''INSERT OR REPLACE INTO student_test(student_id, test_id, concept, question_no, question, answer, mark) 
                                  VALUES(?, ?, ?, ?, ?, ?, ?)''', 
                               (row['student_id'], row['test_id'], row['concept'], row['question_no'], 
                                row['question'], row['answer'], row['mark']))
            connection.commit()

            # Finally clear the data from session state
            st.session_state.test_data = {'student_id': [], 'test_id': [], 'question_no': [],
                                          'concept': [], 'question': [], 'answer': [], 'mark': []}

            st.markdown(f'<h5 style="color: green;">Test completed! Your responses have been submitted</h5>',
                        unsafe_allow_html=True)
            # Trigger a rerun to Refresh the Page
            st.rerun()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def user_id():
        connection = sqlite3.connect('database/ems.db')
        cursor = connection.cursor()

        cursor.execute('''SELECT DISTINCT user_id FROM login_credentials
                          ORDER BY user_id''')

        result = cursor.fetchall()

        user_id = [i[0] for i in result]

        return user_id


    def create_status_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''CREATE TABLE IF NOT EXISTS status(
                                identifier      TEXT PRIMARY KEY,
                                status          TEXT)''')

            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def delete_exam_marks_status_table(identifier, status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''DELETE FROM status
                              WHERE identifier=?''', (identifier,))
            connection.commit()

        except sqlite3.IntegrityError:
            if identifier == 'upload_portal' and status == 'close':
                pass
            else:
                add_vertical_space(2)
                st.markdown(f'<h5 style="text-position:center;color:orange;">Integrity error</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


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
                add_vertical_space(2)
                st.markdown(f'<h5 style="text-position:center;color:orange;">Integrity error</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def get_student_attendance(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT date, status FROM student_attendance
                              WHERE student_id=?
                              ORDER BY date DESC''', (student_id,))
            result = cursor.fetchall()

            if len(result) > 0:
                index = [i for i in range(1, len(result) + 1)]
                columns = ['date', 'status']

                df = pd.DataFrame(result, columns=columns, index=index)
                df = df.rename_axis('s.no')
                return df
            else:
                return pd.DataFrame(columns=['date', 'status'])

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return pd.DataFrame(columns=['date', 'status'])

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def get_student_badges(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT badge_name, badge_desc, date_earned FROM student_badges
                              WHERE student_id=?
                              ORDER BY date_earned DESC''', (student_id,))
            result = cursor.fetchall()

            if len(result) > 0:
                index = [i for i in range(1, len(result) + 1)]
                columns = ['badge_name', 'badge_desc', 'date_earned']

                df = pd.DataFrame(result, columns=columns, index=index)
                df = df.rename_axis('s.no')
                return df
            else:
                return pd.DataFrame(columns(['badge_name', 'badge_desc', 'date_earned']))

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return pd.DataFrame(columns=['badge_name', 'badge_desc', 'date_earned'])

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def get_student_iq_test(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT score, level, date_taken FROM student_iq_test
                              WHERE student_id=?''', (student_id,))
            result = cursor.fetchall()

            if len(result) > 0:
                return result[0]
            else:
                return None

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return None

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def save_student_iq_test(student_id, score, level, date_taken):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO student_iq_test(student_id, score, level, date_taken) 
                              VALUES(?, ?, ?, ?)''', (student_id, score, level, date_taken))
            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def get_subject_materials():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT subject_id, subject_name, video_url, document_url, teacher_id 
                              FROM subject_materials
                              ORDER BY subject_name''')
            result = cursor.fetchall()

            if len(result) > 0:
                index = [i for i in range(1, len(result) + 1)]
                columns = ['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id']

                df = pd.DataFrame(result, columns=columns, index=index)
                df = df.rename_axis('s.no')
                return df
            else:
                return pd.DataFrame(columns=['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id'])

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return pd.DataFrame(columns=['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id'])

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def add_subject_material(subject_id, subject_name, video_url, document_url, teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO subject_materials(subject_id, subject_name, video_url, document_url, teacher_id) 
                              VALUES(?, ?, ?, ?, ?)''', (subject_id, subject_name, video_url, document_url, teacher_id))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">Subject Material Added Successfully</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def get_teacher_students(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT DISTINCT user_id FROM login_credentials
                              WHERE role='student' AND user_id IN (
                                  SELECT student_id FROM teacher_students WHERE teacher_id=?
                              ) ORDER BY user_id''', (teacher_id,))
            result = cursor.fetchall()

            students = [i[0] for i in result]
            return students

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return []

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def add_student_to_teacher(teacher_id, student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR IGNORE INTO teacher_students(teacher_id, student_id) 
                              VALUES(?, ?)''', (teacher_id, student_id))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">Student Added to Class Successfully</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def get_subject_materials_for_teacher(teacher_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT subject_id, subject_name, video_url, document_url, teacher_id 
                              FROM subject_materials
                              WHERE teacher_id=?
                              ORDER BY subject_name''', (teacher_id,))
            result = cursor.fetchall()

            if len(result) > 0:
                index = [i for i in range(1, len(result) + 1)]
                columns = ['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id']

                df = pd.DataFrame(result, columns=columns, index=index)
                df = df.rename_axis('s.no')
                return df
            else:
                return pd.DataFrame(columns=['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id'])

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return pd.DataFrame(columns=['subject_id', 'subject_name', 'video_url', 'document_url', 'teacher_id'])

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def assign_attendance(student_id, date, status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO student_attendance(student_id, date, status) 
                              VALUES(?, ?, ?)''', (student_id, date, status))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">Attendance Assigned Successfully</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def assign_badge(student_id, badge_name, badge_desc, date_earned):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO student_badges(student_id, badge_name, badge_desc, date_earned) 
                              VALUES(?, ?, ?, ?)''', (student_id, badge_name, badge_desc, date_earned))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">Badge Assigned Successfully</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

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
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def add_live_class(class_id, class_name, teacher_id, start_time, end_time, class_link):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''INSERT OR REPLACE INTO live_classes(class_id, class_name, teacher_id, start_time, end_time, class_link) 
                              VALUES(?, ?, ?, ?, ?, ?)''', (class_id, class_name, teacher_id, start_time, end_time, class_link))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">Live Class Created Successfully</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def get_live_classes():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT class_id, class_name, teacher_id, start_time, end_time, class_link 
                              FROM live_classes
                              ORDER BY start_time''')
            result = cursor.fetchall()

            if len(result) > 0:
                index = [i for i in range(1, len(result) + 1)]
                columns = ['class_id', 'class_name', 'teacher_id', 'start_time', 'end_time', 'class_link']

                df = pd.DataFrame(result, columns=columns, index=index)
                df = df.rename_axis('s.no')
                return df
            else:
                return pd.DataFrame(columns=['class_id', 'class_name', 'teacher_id', 'start_time', 'end_time', 'class_link'])

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return pd.DataFrame(columns=['class_id', 'class_name', 'teacher_id', 'start_time', 'end_time', 'class_link'])

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def get_teacher_for_student(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT teacher_id FROM teacher_students
                              WHERE student_id=?''', (student_id,))
            result = cursor.fetchone()

            if result:
                return result[0]
            else:
                return None

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
            return None

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()

    def main():
        sql.create_database()
        sql.create_login_credentials_table()
        sql.create_student_test_table()
        sql.create_student_exam_table()
        sql.create_test_qa_table()
        sql.create_status_table()
        sql.create_student_marks_table()
        sql.create_student_attendance_table()
        sql.create_student_badges_table()
        sql.create_student_iq_test_table()
        sql.create_subject_materials_table()
        sql.create_teacher_students_table()
        sql.create_live_class_table()
        sql.add_user_login_credentials_table(user_id='admin', password='admin', role='admin')
        sql.migrate_status_table(identifier='upload_portal', status='close')



class admin:

    def account_login(role):
        col1, col2, col3, col4 = st.columns([0.1, 0.4, 0.4, 0.1], gap='medium')

        with col2:
            user_id = st.text_input(label='User ID')

        with col3:
            password = st.text_input(label='Password', type='password')

        if user_id == '' and password == '':
            add_vertical_space(1)
            col1, col2, col3, col4 = st.columns([0.1, 0.4, 0.4, 0.1], gap='medium')

            with col2:
                st.markdown(f'<h5 style="color: orange;">Please Enter User ID and Password</h5>',
                            unsafe_allow_html=True)

        elif user_id != '' and password != '':
            add_vertical_space(1)
            col1, col2, col3, col4 = st.columns([0.1, 0.4, 0.4, 0.1], gap='medium')

            with col2:
                status = sql.login_credentials_verification(user_id, password, role)

            return user_id, status


    def view_user():
        connection = sqlite3.connect('database/ems.db')
        cursor = connection.cursor()

        cursor.execute('''SELECT user_id, role FROM login_credentials
                          ORDER BY user_id''')
        result = cursor.fetchall()

        index = [i for i in range(1, len(result) + 1)]
        columns = ['user_id', 'role']

        df = pd.DataFrame(result, columns=columns, index=index)
        df = df.rename_axis('s.no')
        df = pd.DataFrame(df)
        st.dataframe(df)


    def add_user():
        add_vertical_space(1)
        try:
            with st.form('Add User'):
                add_vertical_space(1)
                col4, col5, col6 = st.columns([0.3, 0.3, 0.4], gap='medium')

                with col4:
                    user_id = st.text_input(label='User ID ')
                    add_vertical_space(1)
                    add_user = st.form_submit_button(label='Add User')
                    add_vertical_space(1)

                with col5:
                    password = st.text_input(label='Password ', type='password')

                with col6:
                    # Create the target folder if it doesn't exist
                    os.makedirs(os.path.join('Result','handwriting','matched','concepts'), exist_ok=True)

                    # Check Subfolders inside the concepts folder or not
                    if len(os.listdir(os.path.join('Result','handwriting','matched','concepts')))==0:
                        option = ['admin', 'teacher', 'student']
                    else:
                        option = ['admin', 'teacher', 'student'] +\
                                 [f'assistant - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))] +\
                                 [f'assistant - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))]
                                
                    # Get User Input 
                    role = st.selectbox(label='Role ', options=option)

            if add_user and user_id != '' and password != '':
                add_vertical_space(1)
                sql.add_user_login_credentials_table(user_id, password, role)

        except Exception as e:
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


    def add_multiple_users():
        add_vertical_space(1)
        try:
            with st.form('Add Multiple Users'):
                add_vertical_space(1)
                # Upload File from User and Submit Button
                login_data_file = st.file_uploader(label='Upload LogIn Data File:', type=['csv', 'xlsx'])
                add_vertical_space(1)
                add_users = st.form_submit_button(label='Add Users')
                add_vertical_space(1)

            if login_data_file is not None and add_users:
                add_vertical_space(1)
                with st.spinner('Processing...'):
                    # Verify the File Type for Reading method
                    if login_data_file.name.endswith('.csv'):
                        df = pd.read_csv(login_data_file)

                    elif login_data_file.name.endswith('.xlsx'):
                        df = pd.read_excel(login_data_file)

                    # Encoded to Password into Hashed Password and Stored in New Column
                    df['password'] = df['password'].apply(lambda x: sql.encode_password(x))

                    # Migrate the Data to SQL table
                    sql.add_multiple_user_login_credentials_table(df)

                # Display the Success Message
                st.markdown(f'<h5 style="text-position:center;color:green;">Users Added Successfully</h5>', unsafe_allow_html=True)
                
                # Trigger a rerun to Refresh the Page
                st.rerun()
        
        except Exception as e:
            # Display the Error Message
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)
        

    def update_user():
        try:
            add_vertical_space(1)
            with st.form('Update User'):
                add_vertical_space(1)
                col7, col8, col9 = st.columns([0.3, 0.3, 0.4], gap='medium')

                with col7:
                    user_id = st.selectbox(label='User ID  ', options=sql.user_id())
                    add_vertical_space(1)
                    update_user = st.form_submit_button(label='Update User')
                    add_vertical_space(1)

                with col8:
                    password = st.text_input(label='Password ', type='password')

                with col9:
                    # Create the target folder if it doesn't exist
                    os.makedirs(os.path.join('Result','handwriting','matched','concepts'), exist_ok=True)

                    # Check Subfolders inside the concepts folder or not
                    if len(os.listdir(os.path.join('Result','handwriting','matched','concepts')))==0:
                        option = ['admin', 'teacher', 'student']
                    else:
                        option = ['admin', 'teacher', 'student'] +\
                                 [f'assistant - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))] +\
                                 [f'supersub - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))] + ['inactive']

                    # Get User Input 
                    role = st.selectbox(label='Role ', options=option)

            if update_user and password != '':
                add_vertical_space(1)
                sql.update_user_login_credentials_table(user_id, password, role)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


    def get_role_delete_user(user_id):
        connection = sqlite3.connect('database/ems.db')
        cursor = connection.cursor()

        cursor.execute('''SELECT role FROM login_credentials
                          WHERE user_id = ? 
                          ORDER BY role''', (user_id,))

        result = cursor.fetchall()

        role_list = [i[0] for i in result]

        return role_list


    def delete_user():
        try:
            add_vertical_space(1)
            col10, col11 = st.columns([0.5, 0.5], gap='medium')

            with col10:
                user_id = st.selectbox(label='User ID   ', options=sql.user_id())
                add_vertical_space(1)
                delete_user = st.button(label='Delete User')
                add_vertical_space(1)

            with col11:
                role = st.selectbox(label='Role   ', options=admin.get_role_delete_user(user_id))

            if delete_user:
                add_vertical_space(1)
                sql.delete_user_login_credentials_table(user_id, role=role)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


    def main():
        try:
            user_id, login_status = admin.account_login(role='admin')

            if login_status == 'LogIn Successfully':
                add_vertical_space(2)

                col1, col2, col3 = st.columns([0.1, 0.8, 0.1], gap='medium')

                with col2:
                    tab1, tab2, tab3, tab4 = st.tabs(['View User', 'Add User', 'Update User', 'Delete User'])

                    with tab1:
                        add_vertical_space(1)
                        admin.view_user()

                    with tab2:
                        # Add Single User Data in SQL Table
                        add_vertical_space(2)
                        st.markdown(f'<h4 style="color:orange;">Add Single User:</h4>', unsafe_allow_html=True)
                        admin.add_user()

                        # Add Multiple Users Data in SQL Table
                        add_vertical_space(2)
                        st.markdown(f'<h4 style="color:orange;">Add Multiple Users:</h4>', unsafe_allow_html=True)
                        admin.add_multiple_users()

                    with tab3:
                        add_vertical_space(1)
                        admin.update_user()

                    with tab4:
                        add_vertical_space(1)
                        admin.delete_user()

        except TypeError:
            pass



class teacher:

    # Function to load and preprocess images from a folder
    def load_images(folder_path):
        images = []

        for file_name in os.listdir(folder_path):
            image_path = os.path.join(folder_path, file_name)
            image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

            try:
                image = cv2.resize(image, (128, 128))
                images.append(image)
            except:
                pass

        return images


    def model_training():
        with st.spinner('Loading the images and labels'):
            data_path = os.path.join('Dataset','images')

            writers = os.listdir(data_path)
            images = []
            labels = []

            for writer_id, writer in enumerate(writers):
                writer_folder = os.path.join(data_path, writer)

                writer_images = teacher.load_images(writer_folder)

                images.extend(writer_images)
                labels.extend([writer_id] * len(writer_images))

                # Convert images and labels to numpy arrays
        with st.spinner('Converting images and labels to numpy arrays'):
            images = np.array(images) / 255.0  # Normalize pixel values
            labels = np.array(labels)

            # Split dataset into training and testing sets
            X_train, X_test, y_train, y_test = train_test_split(images, labels, test_size=0.2, random_state=42)

        # Define the CNN model architecture
        with st.spinner('Define the CNN model architecture and compiling'):
            model = models.Sequential([
                layers.Conv2D(32, (3, 3), activation='relu', input_shape=(128, 128, 1)),
                layers.MaxPooling2D((2, 2)),
                layers.Conv2D(64, (3, 3), activation='relu'),
                layers.MaxPooling2D((2, 2)),
                layers.Flatten(),
                layers.Dense(64, activation='relu'),
                layers.Dense(len(writers), activation='softmax')
            ])

            # Compile the model
            model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])

        # Train the model
        with st.spinner('Training the model'):
            model.fit(X_train, y_train, epochs=10, validation_data=(X_test, y_test))

        # Evaluate the model
        with st.spinner('Evaluate the model'):
            loss, accuracy = model.evaluate(X_test, y_test)

            # Create the target folder if it doesn't exist
            os.makedirs(r'Model', exist_ok=True)

            # Save the trained model
            model.save(os.path.join('Model','trained_model.h5'))


    def model():
        try:
            add_vertical_space(2)
            col1, col2 = st.columns([0.5, 0.5])

            with col1:
                option = st.text_input(label='Please Enter the Student ID:')
                add_vertical_space(1)
                submit = st.button(label='Submit ')

            if submit and option != '':
                if option in os.listdir(os.path.join('Dataset','images')):
                    add_vertical_space(2)
                    teacher.model_training()
                    st.markdown(f'<h5 style="color: green;">Model Trained Successfully</h5>', unsafe_allow_html=True)

                else:
                    add_vertical_space(2)
                    st.markdown(f'<h5 style="color: orange;">{option} Handwriting Samples are not available</h5>',
                                unsafe_allow_html=True)

        except ValueError:
            add_vertical_space(1)
            st.markdown(f'<h5 style="color: orange;">Handwriting Sample Images are required for Model Training</h5>',
                        unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(1)
            st.markdown(f'<h5 style="color: orange;">{e}</h5>', unsafe_allow_html=True)


    def predict_writer(input_image):
        try:
            os.makedirs(r'Model', exist_ok=True)  # Create the target folder if it doesn't exist

            model = load_model(os.path.join('Model','trained_model.h5'))  # Load the trained model

            image = Image.open(input_image)  # Convert PIL image to BytesIO object

            image_np = np.array(image.convert('L'))  # Convert to grayscale

            resized_image = cv2.resize(image_np, (128, 128))  # Resize image to match model input shape

            preprocessed_image = resized_image / 255.0  # Normalize pixel values

            input_data = np.expand_dims(preprocessed_image, axis=0)  # Add batch dimension

            predictions = model.predict(input_data)

            writer_id = np.argmax(predictions)

            return writer_id

        except OSError:
            st.markdown(f'<h5 style="color:orange;">Trained Model is Required for Handwriting Verification</h5>',
                        unsafe_allow_html=True)

        except Exception as e:
            st.markdown(f'<h5 style="color:orange;">{e}</h5>', unsafe_allow_html=True)


    def handwriting_verification():
        add_vertical_space(2)
        with st.form('Handwriting Verification'):
            add_vertical_space(1)
            # teacher upload the Student Answer Sheet images for Handwriting verification
            answer_sheet_images = st.file_uploader(label='Upload Answer Sheets:', type=['jpg', 'jpeg', 'png'],
                                                   accept_multiple_files=True)

            add_vertical_space(1)
            submit = st.form_submit_button(label='Submit')
            add_vertical_space(1)

        if submit and answer_sheet_images != []:
            add_vertical_space(1)
            with st.spinner('Verifying Handwriting...'):
                for i, answer_sheet_image in enumerate(answer_sheet_images):
                    answer_sheet_name = answer_sheet_image.name  # Ex: ST01_machine learning_Q101.jpeg

                    # Get Student ID from Answer Sheet Name ---------------> [Ex: ST01, machine learning, Q101.jpeg] --> ST01
                    student_id = answer_sheet_name.split('_')[0]
                    concept = answer_sheet_name.split('_')[1]

                    # Predict the writer from the input image
                    predicted_writer_id = teacher.predict_writer(answer_sheet_image)

                    # List of writer names corresponding to their IDs
                    writer_names = os.listdir(os.path.join('Dataset','images'))

                    # Ensure the predicted_writer_id is within the range of writer_names
                    if predicted_writer_id < len(writer_names):
                        # Get the predicted writer's name
                        predicted_writer_name = writer_names[predicted_writer_id]

                        # Compare the predicted writer with the actual writer
                        if student_id == predicted_writer_name:
                            img = Image.open(answer_sheet_image)

                            # Create the target folder if it doesn't exist
                            os.makedirs(os.path.join('Result','handwriting','matched','concepts', concept), exist_ok=True)
                            img.save(os.path.join('Result','handwriting','matched','concepts',concept,answer_sheet_name))

                            # Create the student_id folder if it doesn't exist
                            os.makedirs(os.path.join('Result','handwriting','matched','students',student_id), exist_ok=True)
                            img.save(os.path.join('Result','handwriting','matched','students',student_id,answer_sheet_name))

                        else:
                            img = Image.open(answer_sheet_image)

                            # Create the target folder if it doesn't exist
                            os.makedirs(os.path.join('Result','handwriting','mismatched'), exist_ok=True)
                            img.save(os.path.join('Result','handwriting','mismatched', answer_sheet_name))

                    else:
                        st.markdown(f'<h5 style="color:orange;">Prediction out of range for {answer_sheet_name}</h5>', unsafe_allow_html=True)

                # Create the target folder if it doesn't exist
                os.makedirs(os.path.join('Result','handwriting','mismatched'), exist_ok=True)

                # Make List for Mismatched Handwriting Images
                mismatch_image_list = os.listdir(os.path.join('Result','handwriting','mismatched'))

                # If All Images are Matched
                if len(mismatch_image_list) == 0:
                    st.markdown(
                        f'<h5 style="text-align: center;color: green;">All Answer Sheets are Handwriting Matched</h5>',
                        unsafe_allow_html=True)

                else:
                    mismatch_image_dict = {'user_id': [], 'concept': [], 'question_number': []}

                    for i in mismatch_image_list:
                        mismatched_user_id = i.split('_')[0]
                        mismatched_concept = i.split('_')[1]
                        mismatched_question_number = i.split('_')[2].split('.')[0]
                        mismatch_image_dict['user_id'].append(mismatched_user_id)
                        mismatch_image_dict['concept'].append(mismatched_concept)
                        mismatch_image_dict['question_number'].append(mismatched_question_number)

                    mismatch_image_df = pd.DataFrame(mismatch_image_dict)
                    add_vertical_space(1)
                    st.markdown(f'<h5 style="color: orange;">Mismatched Handwriting Details:</h5>',
                                unsafe_allow_html=True)
                    add_vertical_space(1)
                    st.dataframe(mismatch_image_df)


    def delete_data_test_qa_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''DELETE FROM test_qa''')
            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def test_qa_upload():
        add_vertical_space(1)
        test_qa = st.file_uploader(label='', type=['csv', 'xlsx'])
        
        if test_qa is not None:
            with st.spinner('Uploading the Test QA...'):
                # Verify the File Type for Reading method
                if test_qa.name.endswith('.csv'):
                    df = pd.read_csv(test_qa)

                elif test_qa.name.endswith('.xlsx'):
                    df = pd.read_excel(test_qa)

                # Deleting the Previous QA Data from test_qa table
                teacher.delete_data_test_qa_table()

                # Uploading the New QA Data to test_qa table
                sql.migrate_test_qa_table(df)


    def user_id():
        connection = sqlite3.connect('database/ems.db')
        cursor = connection.cursor()

        cursor.execute('''SELECT DISTINCT user_id FROM login_credentials
                          WHERE role NOT IN ('admin', 'teacher')
                          ORDER BY user_id''')

        result = cursor.fetchall()

        user_id = [i[0] for i in result]

        return user_id


    def view_user():
        connection = sqlite3.connect('database/ems.db')
        cursor = connection.cursor()

        cursor.execute('''SELECT user_id, role FROM login_credentials
                          WHERE role NOT IN ('admin','teacher')
                          ORDER BY user_id''')
        result = cursor.fetchall()

        index = [i for i in range(1, len(result) + 1)]
        columns = ['user_id', 'role']

        df = pd.DataFrame(result, columns=columns, index=index)
        df = df.rename_axis('s.no')
        df = pd.DataFrame(df)
        st.dataframe(df)


    def update_user_role(user_id, role):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''UPDATE login_credentials
                              SET role=?
                              WHERE user_id=?''', (role, user_id))
            connection.commit()

            st.markdown(f'<h5 style="color: green;">User Role Updated Successfully</h5>', unsafe_allow_html=True)
            # Trigger a rerun to Refresh the Page
            st.rerun()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def update_user():
        try:
            add_vertical_space(1)
            with st.form('Update User'):
                add_vertical_space(1)
                col1, col2 = st.columns([0.5, 0.5], gap='medium')

                with col1:
                    user_id = st.selectbox(label='User ID  ', options=teacher.user_id())

                with col2:
                    # Create the target folder if it doesn't exist
                    os.makedirs(os.path.join('Result','handwriting','matched','concepts'), exist_ok=True)

                    # Check Subfolders inside the concepts folder or not
                    if len(os.listdir(os.path.join('Result','handwriting','matched','concepts')))==0:
                        option = ['admin', 'teacher', 'student']
                    else:
                        option = ['student'] + [f'assistant - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))] +\
                                [f'supersub - {i}' for i in os.listdir(os.path.join('Result','handwriting','matched','concepts'))] + ['inactive']

                    # Get User Input 
                    role = st.selectbox(label='Role  ', options=option)

                add_vertical_space(1)
                update_user = st.form_submit_button(label='Update User')
                add_vertical_space(1)

            if update_user:
                add_vertical_space(1)
                teacher.update_user_role(user_id, role)

        except Exception as e:
            add_vertical_space(1)
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


    def get_test_id_list():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT DISTINCT test_id FROM student_test''')
            connection.commit()

            result = cursor.fetchall()

            if len(result) > 0:
                df = pd.DataFrame(result)
                df = df[0].to_list()
                df.sort(reverse=False)
                return df

            else:
                return []

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def get_student_id_list_test():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT DISTINCT student_id FROM student_test''')
            connection.commit()

            result = cursor.fetchall()

            if len(result) > 0:
                df = pd.DataFrame(result)
                df = df[0].to_list()
                df.sort(reverse=False)
                return df

            else:
                return []

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_test_status():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, test_id, concept, SUM(mark) as mark
                              FROM student_test 
                              GROUP BY student_id, test_id, concept
                              ORDER BY test_id, concept ASC, mark DESC''')
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'test_id', 'concept', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def filter_student_test_status(condition):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            query = f'''SELECT student_id, test_id, concept, SUM(mark) as mark
                        FROM student_test 
                        WHERE {condition} 
                        GROUP BY student_id, test_id, concept
                        ORDER BY test_id, concept ASC, mark DESC'''
            
            cursor.execute(query)
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'test_id', 'concept', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def get_exam_id_list():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT DISTINCT exam_id FROM student_exam''')
            connection.commit()

            result = cursor.fetchall()

            if len(result) > 0:
                df = pd.DataFrame(result)
                exam_id_list = df[0].to_list()
                exam_id_list.sort(reverse=False)
                return exam_id_list

            else:
                return []

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def get_student_id_list_exam():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT DISTINCT student_id FROM student_exam''')
            connection.commit()

            result = cursor.fetchall()

            if len(result) > 0:
                df = pd.DataFrame(result)
                df = df[0].to_list()
                df.sort(reverse=False)
                return df

            else:
                return []

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_exam_status():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, exam_id, concept, question_no, mark, evaluator_id
                              FROM student_exam 
                              GROUP BY student_id, exam_id, concept, question_no, mark, evaluator_id
                              ORDER BY question_no, concept, exam_id ASC, mark DESC''')
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark', 'evaluator_id']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def filter_student_exam_status(condition):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            query = f'''SELECT student_id, exam_id, concept, question_no, mark, evaluator_id
                        FROM student_exam 
                        WHERE {condition}
                        GROUP BY student_id, exam_id, concept, question_no, mark, evaluator_id
                        ORDER BY question_no, concept, exam_id ASC, mark DESC'''
            
            cursor.execute(query)
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark', 'evaluator_id']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_exam_status_average():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, exam_id, concept, question_no, AVG(mark) as mark
                              FROM student_exam 
                              GROUP BY student_id, exam_id, concept, question_no
                              ORDER BY exam_id, student_id, question_no ASC''')
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_exam_status_maximum():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, exam_id, concept, question_no, MAX(mark) as mark
                              FROM student_exam  
                              GROUP BY student_id, exam_id, concept, question_no
                              ORDER BY exam_id, student_id, question_no ASC''')
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def filter_student_exam_status_average(condition):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            query = f'''SELECT student_id, exam_id, concept, question_no, AVG(mark) as mark
                        FROM student_exam 
                        WHERE {condition}
                        GROUP BY student_id, exam_id, concept, question_no
                        ORDER BY exam_id, student_id, question_no ASC'''
            
            cursor.execute(query)
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def filter_student_exam_status_maximum(condition):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            query = f'''SELECT student_id, exam_id, concept, question_no, MAX(mark) as mark
                        FROM student_exam  
                        WHERE {condition}
                        GROUP BY student_id, exam_id, concept, question_no
                        ORDER BY exam_id, student_id, question_no ASC'''
            
            cursor.execute(query)
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def migrate_student_exam_status_average(exam_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, exam_id, concept, question_no, AVG(mark) as mark
                              FROM student_exam 
                              WHERE exam_id=? 
                              GROUP BY student_id, exam_id, concept, question_no
                              ORDER BY exam_id, student_id, question_no ASC''', (exam_id,))
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def migrate_student_exam_status_maximum(exam_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT student_id, exam_id, concept, question_no, MAX(mark) as mark
                              FROM student_exam 
                              WHERE exam_id=?  
                              GROUP BY student_id, exam_id, concept, question_no
                              ORDER BY exam_id, student_id, question_no ASC                              ''', (exam_id,))
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def update_answer_sheet_upload_portal(status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''UPDATE status
                              SET status=?
                              WHERE identifier=?''', (status, 'upload_portal'))
            connection.commit()

            if status == 'open':
                st.markdown(f'<h5 style="color: green;">Answer Sheet Upload Portal Opened Successfully</h5>',
                            unsafe_allow_html=True)
            elif status == 'close':
                st.markdown(f'<h5 style="color: green;">Answer Sheet Upload Portal Closed Successfully</h5>',
                            unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def mark_delete_student_marks_table(exam_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''DELETE FROM student_marks
                              WHERE exam_id=?''', (exam_id,))
            connection.commit()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def migrate_student_marks_table(df, identifier, status):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            for _, row in df.iterrows():
                cursor.execute('''INSERT OR REPLACE INTO student_marks(student_id, exam_id, concept, question_no, mark) 
                                  VALUES(?, ?, ?, ?, ?)''', 
                               (row['student_id'], row['exam_id'], row['concept'], row['question_no'], row['mark']))
            connection.commit()

            # Update Status table
            sql.migrate_status_table(identifier, status)

            st.markdown(f'<h5 style="color: green;">Marks Updated Successfully</h5>', unsafe_allow_html=True)
            # Trigger a rerun to Refresh the Page
            st.rerun()

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def view_status_table():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT * FROM status''')
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['identifier', 'status']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            st.dataframe(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def marks_approval_status_update():
        col1, col2, col3 = st.columns([0.4, 0.4, 0.2], gap='medium')
        with col1:
            identifier = st.selectbox(label='identifier', options=['upload_portal'] + teacher.get_exam_id_list())
        with col2:
            if identifier == 'upload_portal':
                status = st.selectbox(label='status', options=['close', 'open'])
            else:
                status = st.selectbox(label='status ', options=['remove', 'average marks', 'maximum marks'])

        add_vertical_space(1)
        update = st.button('Update')
        add_vertical_space(1)

        if update and identifier == 'upload_portal' and status == 'open':
            teacher.update_answer_sheet_upload_portal(status='open')

        elif update and identifier == 'upload_portal' and status == 'close':
            teacher.update_answer_sheet_upload_portal(status='close')

        elif update and identifier != 'upload_portal' and status == 'remove':
            teacher.mark_delete_student_marks_table(exam_id=identifier)
            sql.delete_exam_marks_status_table(identifier, status)
            add_vertical_space(2)
            st.markdown(f'<h5 style="color: green;">Marks Removed Successfully</h5>', unsafe_allow_html=True)

        elif update and identifier != 'upload_portal' and status == 'average marks':
            # Remove Existing Old Marks from table
            teacher.mark_delete_student_marks_table(exam_id=identifier)
            sql.delete_exam_marks_status_table(identifier, status)
            # Add Average Marks in the table
            df = teacher.migrate_student_exam_status_average(exam_id=identifier)
            teacher.migrate_student_marks_table(df, identifier, status)

        elif update and identifier != 'upload_portal' and status == 'maximum marks':
            # Remove Existing Old Marks from table
            teacher.mark_delete_student_marks_table(exam_id=identifier)
            sql.delete_exam_marks_status_table(identifier, status)
            # Add Maximum Marks in the table
            df = teacher.migrate_student_exam_status_maximum(exam_id=identifier)
            teacher.migrate_student_marks_table(df, identifier, status)
            
    def add_subject_material_form():
        try:
            add_vertical_space(1)
            with st.form('Add Subject Material'):
                add_vertical_space(1)
                col1, col2 = st.columns([0.5, 0.5], gap='medium')

                with col1:
                    subject_id = st.text_input(label='Subject ID')
                    subject_name = st.text_input(label='Subject Name')
                    
                with col2:
                    video_url = st.text_input(label='YouTube Video URL')
                    document_url = st.text_input(label='Document URL')
                
                add_vertical_space(1)
                submit = st.form_submit_button(label='Add Subject Material')
                add_vertical_space(1)

            if submit and subject_id and subject_name:
                sql.add_subject_material(subject_id, subject_name, video_url, document_url, teacher_id=st.session_state.get('user_id', 'teacher'))
                
        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)


    def student_status():
        # Student Test Status
        add_vertical_space(2)
        st.markdown(f'<h4 style="color:green;">Student Test Status</h4>', unsafe_allow_html=True)

        if len(teacher.get_test_id_list()) > 0:
            col1, col2 = st.columns([0.5, 0.5], gap='medium')
            with col1:
                test_options = ['Over All'] + teacher.get_test_id_list()
                test_id = st.selectbox(label='Select Test ID', options=test_options)
            with col2:
                student_id_options = ['Over All'] + teacher.get_student_id_list_test()
                student_id = st.selectbox(label='Select Student ID', options=student_id_options)

            add_vertical_space(2)
            if test_id == 'Over All' and student_id == 'Over All':
                teacher.student_test_status()
            elif test_id == 'Over All' and student_id != 'Over All':
                teacher.filter_student_test_status(f"student_id='{student_id}'")
            elif test_id != 'Over All' and student_id == 'Over All':
                teacher.filter_student_test_status(f"test_id='{test_id}'")
            elif test_id != 'Over All' and student_id != 'Over All':
                teacher.filter_student_test_status(f"test_id='{test_id}' AND student_id='{student_id}'")

        else:
            add_vertical_space(1)
            st.markdown(f'<h5 style="color:orange;">No Records Found</h5>', unsafe_allow_html=True)

        # Student Exam Status
        add_vertical_space(2)
        st.markdown(f'<h4 style="color:green;">Student Exam Status</h4>', unsafe_allow_html=True)

        if len(teacher.get_exam_id_list()) > 0:
            col3, col4 = st.columns([0.5, 0.5], gap='medium')
            with col3:
                exam_options = ['Over All'] + teacher.get_exam_id_list()
                exam_id = st.selectbox(label='Select Exam ID', options=exam_options)
            with col4:
                student_id_options = ['Over All'] + teacher.get_student_id_list_exam()
                student_id = st.selectbox(label='Select Student ID ', options=student_id_options)

            add_vertical_space(2)
            if exam_id == 'Over All' and student_id == 'Over All':
                teacher.student_exam_status()

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Average Marks:</h5>', unsafe_allow_html=True)
                teacher.student_exam_status_average()

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Maximum Marks:</h5>', unsafe_allow_html=True)
                teacher.student_exam_status_maximum()


            elif exam_id == 'Over All' and student_id != 'Over All':
                teacher.filter_student_exam_status(f"student_id='{student_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Average Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_average(f"student_id='{student_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Maximum Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_maximum(f"student_id='{student_id}'")


            elif exam_id != 'Over All' and student_id == 'Over All':
                teacher.filter_student_exam_status(f"exam_id='{exam_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Average Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_average(f"exam_id='{exam_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Maximum Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_maximum(f"exam_id='{exam_id}'")


            elif exam_id != 'Over All' and student_id != 'Over All':
                teacher.filter_student_exam_status(f"exam_id='{exam_id}' AND student_id='{student_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Average Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_average(f"exam_id='{exam_id}' AND student_id='{student_id}'")

                add_vertical_space(2)
                st.markdown(f'<h5 style="color:orange;">Maximum Marks:</h5>', unsafe_allow_html=True)
                teacher.filter_student_exam_status_maximum(f"exam_id='{exam_id}' AND student_id='{student_id}'")

        else:
            add_vertical_space(1)
            st.markdown(f'<h5 style="color:orange;">No Records Found</h5>', unsafe_allow_html=True)

        add_vertical_space(3)
        st.markdown(f'<h5 style="color:green;">Status:</h5>', unsafe_allow_html=True)
        teacher.marks_approval_status_update()

        # Viwe Status Table
        add_vertical_space(1)
        with st.expander(label='Status:'):
            teacher.view_status_table()

    def view_students():
        try:
            teacher_id = st.session_state.get('user_id', 'teacher')
            students = sql.get_teacher_students(teacher_id)
            if students:
                st.markdown("### Students Assigned to You")
                st.write(students)
            else:
                st.markdown(f'<h5 style="color:orange;">No Students Assigned</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

    def display_subject_materials():
        st.markdown("### Subject Materials")
        teacher_id = st.session_state.get('user_id', 'teacher')
        subject_materials = sql.get_subject_materials_for_teacher(teacher_id)
        if not subject_materials.empty:
            for index, row in subject_materials.iterrows():
                st.markdown(f"**{row['subject_name']}**")
                if row['video_url']:
                    if st.button(f"Watch Video ({row['subject_id']})", key=f"video_{index}"):
                        student.open_url(row['video_url'])
                if row['document_url']:
                    if st.button(f"View Document ({row['subject_id']})", key=f"document_{index}"):
                        student.open_url(row['document_url'])
        else:
            st.markdown(f'<h5 style="color:orange;">No Subject Materials Found</h5>', unsafe_allow_html=True)

    def add_student_to_class():
        try:
            add_vertical_space(1)
            with st.form('Add Student to Class'):
                add_vertical_space(1)
                col1, col2 = st.columns([0.5, 0.5], gap='medium')

                with col1:
                    student_id = st.selectbox(label='Student ID', options=sql.user_id())

                with col2:
                    teacher_id = st.session_state.get('user_id', 'teacher')

                add_vertical_space(1)
                submit = st.form_submit_button(label='Add Student')
                add_vertical_space(1)

            if submit and student_id:
                sql.add_student_to_teacher(teacher_id, student_id)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

    def assign_attendance():
        try:
            add_vertical_space(1)
            with st.form('Assign Attendance'):
                add_vertical_space(1)
                col1, col2, col3 = st.columns([0.3, 0.3, 0.4], gap='medium')

                with col1:
                    student_id = st.selectbox(label='Student ID', options=sql.user_id())

                with col2:
                    date = st.date_input(label='Date')

                with col3:
                    status = st.selectbox(label='Status', options=['Present', 'Absent'])

                add_vertical_space(1)
                submit = st.form_submit_button(label='Assign Attendance')
                add_vertical_space(1)

            if submit and student_id and date and status:
                sql.assign_attendance(student_id, date.strftime('%Y-%m-%d'), status)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

    def assign_badges():
        try:
            add_vertical_space(1)
            with st.form('Assign Badge'):
                add_vertical_space(1)
                col1, col2, col3, col4 = st.columns([0.3, 0.3, 0.2, 0.2], gap='medium')

                with col1:
                    student_id = st.selectbox(label='Student ID', options=sql.user_id())

                with col2:
                    badge_name = st.text_input(label='Badge Name')

                with col3:
                    badge_desc = st.text_input(label='Badge Description')

                with col4:
                    date_earned = st.date_input(label='Date Earned')

                add_vertical_space(1)
                submit = st.form_submit_button(label='Assign Badge')
                add_vertical_space(1)

            if submit and student_id and badge_name and badge_desc and date_earned:
                sql.assign_badge(student_id, badge_name, badge_desc, date_earned.strftime('%Y-%m-%d'))

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

    def create_live_class():
        try:
            add_vertical_space(1)
            with st.form('Create Live Class'):
                add_vertical_space(1)
                col1, col2, col3 = st.columns([0.3, 0.3, 0.4], gap='medium')

                with col1:
                    class_id = st.text_input(label='Class ID')
                    class_name = st.text_input(label='Class Name')

                with col2:
                    start_time = st.time_input(label='Start Time')
                    end_time = st.time_input(label='End Time')

                with col3:
                    class_link = st.text_input(label='Class Link')

                add_vertical_space(1)
                submit = st.form_submit_button(label='Create Live Class')
                add_vertical_space(1)

            if submit and class_id and class_name and start_time and end_time and class_link:
                teacher_id = st.session_state.get('user_id', 'teacher')
                sql.add_live_class(class_id, class_name, teacher_id, start_time.strftime('%H:%M:%S'), end_time.strftime('%H:%M:%S'), class_link)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

    def main():
        try:
            user_id, login_status = admin.account_login(role='teacher')

            if login_status == 'LogIn Successfully':
                st.session_state['user_id'] = user_id
                add_vertical_space(2)
                col1, col2, col3 = st.columns([0.1, 0.8, 0.1])
                with col2:
                    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11 = st.tabs(
                        ['Model Training', 'Handwriting Verification', 'Test QA Upload',
                         'Update Role', 'Student Status', 'Subject Materials', 'View Students', 
                         'Add Student', 'Assign Attendance', 'Assign Badges', 'Create Live Class'])
                    with tab1:
                        teacher.model()

                    with tab2:
                        teacher.handwriting_verification()

                    with tab3:
                        teacher.test_qa_upload()

                    with tab4:
                        add_vertical_space(2)
                        teacher.update_user()
                        add_vertical_space(2)
                        with st.expander('View User'):
                            teacher.view_user()

                    with tab5:
                        teacher.student_status()
                        
                    with tab6:
                        add_vertical_space(2)
                        teacher.add_subject_material_form()
                        add_vertical_space(2)
                        st.markdown(f'<h4 style="color:green;">Subject Materials</h4>', unsafe_allow_html=True)
                        teacher.display_subject_materials()

                    with tab7:
                        teacher.view_students()

                    with tab8:
                        teacher.add_student_to_class()

                    with tab9:
                        teacher.assign_attendance()

                    with tab10:
                        teacher.assign_badges()

                    with tab11:
                        teacher.create_live_class()

        except TypeError:
            pass



class student:

    def retrive_qa():
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT * FROM test_qa''')

            s = cursor.fetchall()

            index = [i for i in range(1, len(s) + 1)]
            columns = ['test_id', 'concept', 'question_no', 'question', 'option_a', 'option_b', 'option_c', 'option_d', 'answer']

            df = pd.DataFrame(s, columns=columns, index=index)
            df = df.rename_axis('s.no')
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_test_status_verification(student_id, test_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT * FROM student_test
                              WHERE student_id=? AND test_id=?''', (student_id, test_id))
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'test_id', 'concept', 'question_no', 'question', 'answer', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            return df

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def test_id_and_question_selection(df):
        # Display Test ID and Student can select the Question Number
        col1, col3 = st.columns([0.8, 0.2])

        with col1:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-align: center; color: orange;">Test ID: {df.iloc[0, 0]}</h5>',
                        unsafe_allow_html=True)

        with col3:
            question_number = st.number_input(label='', min_value=1, max_value=len(df), value=1, step=1)

        return question_number


    def test_qa_form(question_number, df):
        # Display the Questions with Options in Test Tab
        with st.form('student_test'):
            # question number match to index number to retrieve QA from dataframe
            i = question_number - 1

            question_no = df.iloc[i, 2]
            question_text = df.iloc[i, 3]
            option_a = df.iloc[i, 4]
            option_b = df.iloc[i, 5]
            option_c = df.iloc[i, 6]
            option_d = df.iloc[i, 7]

            question = f'Q{question_no}. {question_text}'
            options = [option_a, option_b, option_c, option_d]

            # Display the Question and Options
            student_option = st.radio(label=question, options=options, index=None)

            submit = st.form_submit_button(label='Submit')

            return student_option, submit


    def write_test(user_id, df, test_status_df):
        # data stored in session state ---> because page automatically refreshed when select the next question, so saved data Erased automatically.
        if 'test_data' not in st.session_state:
            st.session_state.test_data = {'student_id': [], 'test_id': [], 'concept': [],
                                          'question_no': [], 'question': [], 'answer': [], 'mark': []}

        if len(test_status_df) == 0:
            # Display the test_id and student select question number
            question_number = student.test_id_and_question_selection(df)
            i = question_number - 1

            # Display the Questions with Options in Test Tab
            student_option, submit = student.test_qa_form(question_number, df)

            # Store the data in session state
            if submit and student_option is not None:
                if question_number not in st.session_state.test_data['question_no']:
                    st.session_state.test_data['student_id'].append(user_id)
                    st.session_state.test_data['test_id'].append(df.iloc[0, 0])
                    st.session_state.test_data['question_no'].append(question_number)
                    st.session_state.test_data['concept'].append(df.iloc[i, 1])
                    st.session_state.test_data['question'].append(df.iloc[i, 3])
                    st.session_state.test_data['answer'].append(student_option)
                    st.session_state.test_data['mark'].append(1 if student_option == df.iloc[i, 8] else 0)

                # Update the Answer and Mark in session state
                else:
                    st.session_state.test_data['answer'][i] = student_option
                    st.session_state.test_data['mark'][i] = 1 if student_option == df.iloc[i, 8] else 0

            elif submit:
                st.markdown(f'<h5 style="color:orange;">Please Select an option</h5>', unsafe_allow_html=True)

            # Display the Test Status
            with st.expander(label='View Test Status'):
                expander_df = pd.DataFrame(st.session_state.test_data, 
                                          columns=['student_id', 'test_id', 'concept', 'question_no', 
                                                   'question', 'answer', 'mark'])
                expander_df.drop(columns=['student_id', 'test_id', 'mark'], inplace=True)
                expander_df = expander_df.sort_values(by='question_no', ascending=True)
                expander_df = expander_df.reset_index(drop=True)
                st.dataframe(expander_df)

            # Finish test
            add_vertical_space(1)
            finish = st.button(label='Finish')

            # make a dataframe & Sort by question_no and Reset index
            test_df = pd.DataFrame(st.session_state.test_data, 
                                   columns=['student_id', 'test_id', 'concept', 'question_no', 
                                            'question', 'answer', 'mark'])
            test_df = test_df.sort_values(by='question_no', ascending=True)
            test_df = test_df.reset_index(drop=True)

            # migrate the data into student_test table in SQL
            if finish and len(df) == len(test_df):
                sql.migrate_student_test_table(test_df)

            elif finish:
                st.markdown(f'<h5 style="color: orange;">Test Incomplete! Answer all questions before submitting</h5>',
                            unsafe_allow_html=True)

        else:
            add_vertical_space(2)
            st.markdown(f'<h3 style="text-align:center; color:orange;">No Pending Tests</h3>', unsafe_allow_html=True)


    def student_test_status(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT test_id, concept, SUM(mark) as mark
                              FROM student_test
                              WHERE student_id=?
                              GROUP BY test_id, concept
                              ORDER BY test_id ASC, mark DESC''', (student_id,))
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['test_id', 'concept', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            if len(df) > 0:
                st.dataframe(df)
                return df
            else:
                st.markdown(f'<h5 style="color:orange;">No Records Found</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()


    def student_exam_status(student_id):
        try:
            connection = sqlite3.connect('database/ems.db')
            cursor = connection.cursor()

            cursor.execute('''SELECT * FROM student_marks
                              WHERE student_id = ?''', (student_id,))
            result = cursor.fetchall()

            index = [i for i in range(1, len(result) + 1)]
            columns = ['student_id', 'exam_id', 'concept', 'question_no', 'mark']

            df = pd.DataFrame(result, columns=columns, index=index)
            df = df.rename_axis('s.no')
            df = pd.DataFrame(df)
            if len(df) > 0:
                st.dataframe(df)
                return df
            else:
                st.markdown(f'<h5 style="color:orange;">No Records Found</h5>', unsafe_allow_html=True)

        except Exception as e:
            add_vertical_space(2)
            st.markdown(f'<h5 style="text-position:center;color:orange;">{e}</h5>', unsafe_allow_html=True)

        finally:
            # close the connection
            if connection:
                cursor.close()
                connection.close()
                
    def take_iq_test():
        if 'iq_test_started' not in st.session_state:
            st.session_state.iq_test_started = False
            st.session_state.iq_test_questions = []
            st.session_state.iq_test_answers = []
            st.session_state.iq_test_current_question = 0
            st.session_state.iq_test_score = 0
            
        if not st.session_state.iq_test_started:
            st.markdown("### IQ Test")
            st.markdown("This test will assess your cognitive abilities with 5 multiple-choice questions.")
            st.markdown("Your results will determine your learning path in the system.")
            
            if st.button("Start IQ Test"):
                # Generate 5 IQ test questions
                questions = [
                    {
                        "question": "If a sequence follows the pattern: 2, 6, 12, 20, 30, what is the next number?",
                        "options": ["42", "40", "36", "48"],
                        "answer": "42"
                    },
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
                    }
                ]
                
                # Store questions in session state
                st.session_state.iq_test_questions = questions
                st.session_state.iq_test_started = True
                st.rerun()
        
        else:
            # Display current question
            current_q = st.session_state.iq_test_current_question
            
            if current_q < 5:
                question = st.session_state.iq_test_questions[current_q]
                
                st.markdown(f"### Question {current_q + 1}")
                st.markdown(question["question"])
                
                answer = st.radio("Select your answer:", question["options"], key=f"q{current_q}")
                
                if st.button("Next Question"):
                    # Save answer
                    st.session_state.iq_test_answers.append(answer)
                    
                    # Check if answer is correct
                    if answer == question["answer"]:
                        st.session_state.iq_test_score += 1
                    
                    # Move to next question
                    st.session_state.iq_test_current_question += 1
                    st.rerun()
            else:
                # Test completed, show results
                score = st.session_state.iq_test_score
                
                st.markdown(f"### IQ Test Results")
                st.markdown(f"Your score: {score}/5")
                
                # Determine level based on score
                if score > 3:
                    level = "advanced"
                    st.markdown("You've been placed in the **Advanced Class**. You'll receive detailed explanations with advanced vocabulary.")
                elif score == 3:
                    level = "intermediate"
                    st.markdown("You've been placed in the **Intermediate Class**. You'll receive standard textbook-based explanations.")
                else:
                    level = "beginner"
                    st.markdown("You've been placed in the **Beginner Class**. You'll receive simplified explanations for quick understanding.")
                
                # Save results to database
                import datetime
                date_taken = datetime.datetime.now().strftime("%Y-%m-%d")
                
                if st.button("Save Results"):
                    sql.save_student_iq_test(st.session_state.user_id, score, level, date_taken)
                    st.success("Results saved successfully!")
                    
                    # Reset test state
                    st.session_state.iq_test_started = False
                    st.session_state.iq_test_questions = []
                    st.session_state.iq_test_answers = []
                    st.session_state.iq_test_current_question = 0
                    st.session_state.iq_test_score = 0
                    st.rerun()
    
    def display_attendance(student_id):
        st.markdown("### Attendance")
        
        attendance_df = sql.get_student_attendance(student_id)
        
        if not attendance_df.empty:
            # Calculate attendance statistics
            total_days = len(attendance_df)
            present_days = len(attendance_df[attendance_df['status'] == 'Present'])
            attendance_percentage = (present_days / total_days) * 100 if total_days > 0 else 0
            
            # Display attendance statistics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Days", total_days)
            with col2:
                st.metric("Present Days", present_days)
            with col3:
                st.metric("Attendance %", f"{attendance_percentage:.1f}%")
            
            # Display attendance records
            st.dataframe(attendance_df)
        else:
            st.info("No attendance records found.")
    
    def display_badges(student_id):
        st.markdown("### Badges")
        
        badges_df = sql.get_student_badges(student_id)
        
        if not badges_df.empty:
            # Display badge count
            st.metric("Total Badges", len(badges_df))
            
            # Display badges in a grid
            cols = st.columns(3)
            for i, (_, row) in enumerate(badges_df.iterrows()):
                with cols[i % 3]:
                    st.markdown(f"""
                    <div style="border:1px solid #ddd; border-radius:10px; padding:10px; margin:5px; text-align:center;">
                        <h4>{row['badge_name']}</h4>
                        <p>{row['badge_desc']}</p>
                        <small>Earned on: {row['date_earned']}</small>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No badges earned yet. Complete activities to earn badges!")
    
    def chat_with_ai(student_id):
        st.markdown("### Chat with AI Assistant")
        
        try:
            # Check if API key is in environment variables
            api_key = "AIzaSyBrNHRtMFniGGD2BUMrCTJE83G-6ALm6QY"
            if not api_key:
                st.warning("Gemini API key not found. Please contact your administrator.")
                return
                
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash-001')
            
            # Initialize chat history in session state if not exists
            if 'chat_history' not in st.session_state:
                st.session_state.chat_history = []
            
            # Get student's IQ test level for adaptive responses
            iq_test_result = sql.get_student_iq_test(student_id)
            if iq_test_result:
                # Unpack the tuple returned from get_student_iq_test
                score, iq_level, date_taken = iq_test_result
            else:
                iq_level = "beginner"  # Default level
                
            # Display chat history
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
            
            # Input for new message
            user_input = st.chat_input("Ask a question...")
            
            if user_input:
                # Add user message to chat history
                st.session_state.chat_history.append({"role": "user", "content": user_input})
                
                # Construct prompt based on student's level
                system_prompt = f"""You are an educational AI assistant. The student's level is {iq_level}.
                Adjust your responses accordingly:
                - For beginner: Use simple language and basic concepts
                - For intermediate: Use standard academic language
                - For advanced: Use technical terms and detailed explanations
                """
                
                prompt = f"{system_prompt}\n\nStudent: {user_input}"
                
                # Generate AI response
                response = model.generate_content(prompt)
                ai_response = response.text
                
                # Add AI response to chat history
                st.session_state.chat_history.append({"role": "assistant", "content": ai_response})
                
                # Rerun to display updated chat history
                st.rerun()
                    
        except Exception as e:
            st.error(f"Error: {e}")

    def display_subject_materials():
        st.markdown("### Subject Materials")
        teacher_id = st.session_state.get('teacher_id', None)
        if teacher_id:
            subject_materials = sql.get_subject_materials_for_teacher(teacher_id)
            if not subject_materials.empty:
                for index, row in subject_materials.iterrows():
                    st.markdown(f"**{row['subject_name']}**")
                    if row['video_url']:
                        if st.button(f"Watch Video ({row['subject_id']})", key=f"video_{index}"):
                            student.open_url(row['video_url'])
                    if row['document_url']:
                        if st.button(f"View Document ({row['subject_id']})", key=f"document_{index}"):
                            student.open_url(row['document_url'])
            else:
                st.markdown(f'<h5 style="color:orange;">No Subject Materials Found</h5>', unsafe_allow_html=True)
        else:
            st.markdown(f'<h5 style="color:orange;">No Teacher Assigned</h5>', unsafe_allow_html=True)

    def open_url(url):
        js = f"window.open('{url}')"  # New tab or window
        html = f'<img src onerror="{js}">'
        div = f'<div>{html}</div>'
        st.markdown(div, unsafe_allow_html=True)

    def join_live_class():
        st.markdown("### Join Live Class")
        live_classes = sql.get_live_classes()
        if not live_classes.empty:
            for index, row in live_classes.iterrows():
                st.markdown(f"**{row['class_name']}** by {row['teacher_id']}")
                st.markdown(f"Start Time: {row['start_time']}")
                st.markdown(f"End Time: {row['end_time']}")
                if st.button(f"Join Class ({row['class_id']})", key=f"class_{index}"):
                    student.open_url(row['class_link'])
        else:
            st.markdown(f'<h5 style="color:orange;">No Live Classes Available</h5>', unsafe_allow_html=True)

    @classmethod
    def main(cls):
        try:
            user_id, login_status = admin.account_login(role='student')
            
            if login_status == 'LogIn Successfully':
                st.session_state['user_id'] = user_id
                add_vertical_space(2)
                
                # Get the teacher ID for the student
                teacher_id = sql.get_teacher_for_student(user_id)
                st.session_state['teacher_id'] = teacher_id
                
                # Navigation tabs
                tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
                    'Tests', 'Exam Results', 'IQ Assessment', 
                    'Attendance & Badges', 'AI Assistant', 'Subject Materials', 'Live Classes'
                ])
                
                with tab1:
                    add_vertical_space(2)
                    st.markdown("### Available Tests")
                    # Get available tests
                    df = cls.retrive_qa()
                    if len(df) > 0:
                        # Check if student already completed the test
                        test_status_df = cls.student_test_status_verification(user_id, df.iloc[0, 0])
                        cls.write_test(user_id, df, test_status_df)
                        
                        add_vertical_space(2)
                        st.markdown("### Test History")
                        cls.student_test_status(user_id)
                    else:
                        st.info("No tests available at the moment.")
                        
                with tab2:
                    add_vertical_space(2) 
                    st.markdown("### Exam Results")
                    cls.student_exam_status(user_id)
                    
                with tab3:
                    cls.take_iq_test()
                    
                with tab4:
                    col1, col2 = st.columns(2)
                    with col1:
                        cls.display_attendance(user_id)
                    with col2:
                        cls.display_badges(user_id)
                        
                with tab5:
                    cls.chat_with_ai(user_id)
                    
                with tab6:
                    cls.display_subject_materials()

                with tab7:
                    cls.join_live_class()
                    
        except TypeError:
            pass


def main():
    # Initialize configurations
    streamlit_config()
    
    # Initialize database and tables
    sql.main()
    
    # Create page navigation
    with st.sidebar:
        choice = option_menu(
            menu_title="Navigation",
            options=["Home", "Admin", "Teacher", "Student"],
            icons=["house", "person-gear", "person-video3", "person"],
            menu_icon="cast",
            default_index=0
        )
    
    if choice == "Home":
        # Home page content
        st.markdown("""
        ## Welcome to KITS Educational Management System
        
        This system provides:
        - Student Management
        - Course Management  
        - Test & Assessment
        - Attendance Tracking
        - Performance Analytics
        """)
        
    elif choice == "Admin":
        admin.main()
        
    elif choice == "Teacher": 
        teacher.main()
        
    elif choice == "Student":
        student.main()
        
if __name__ == "__main__":
    main()
    
# Add to student class in test.py
def main():
    try:
        user_id, login_status = admin.account_login(role='student')
        
        if login_status == 'LogIn Successfully':
            st.session_state['user_id'] = user_id
            add_vertical_space(2)
            
            # Navigation tabs
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                'Tests', 'Exam Results', 'IQ Assessment', 
                'Attendance & Badges', 'AI Assistant'
            ])
            
            with tab1:
                add_vertical_space(2)
                st.markdown("### Available Tests")
                # Get available tests
                df = student.retrive_qa()
                if len(df) > 0:
                    # Check if student already completed the test
                    test_status_df = student.student_test_status_verification(user_id, df.iloc[0, 0])
                    student.write_test(user_id, df, test_status_df)
                    
                    add_vertical_space(2)
                    st.markdown("### Test History")
                    student.student_test_status(user_id)
                else:
                    st.info("No tests available at the moment.")
                    
            with tab2:
                add_vertical_space(2) 
                st.markdown("### Exam Results")
                student.student_exam_status(user_id)
                
            with tab3:
                student.take_iq_test()
                
            with tab4:
                col1, col2 = st.columns(2)
                with col1:
                    student.display_attendance(user_id)
                with col2:
                    student.display_badges(user_id)
                    
            with tab5:
                student.chat_with_ai(user_id)
                
    except TypeError:
        pass


