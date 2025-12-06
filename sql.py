def get_teacher_students_tracking(teacher_id):
    # ...existing connection code...
    cursor.execute('''SELECT ls.user_id,
                             IFNULL(ROUND(
                                (SELECT COUNT(*) FROM student_attendance 
                                 WHERE student_id = ls.user_id AND status='Present') * 100.0 /
                                (SELECT COUNT(*) FROM student_attendance WHERE student_id = ls.user_id),1
                             ),0) AS attendance_percentage,
                             0 AS performance  -- Replace with actual calculation if available
                      FROM login_credentials AS ls
                      WHERE ls.role='student' AND ls.user_id IN (
                          SELECT student_id FROM teacher_students WHERE teacher_id=?
                      )
                      ORDER BY ls.user_id''', (teacher_id,))
    result = cursor.fetchall()
    tracking = [{"user_id": row[0], "attendance_percentage": row[1], "performance": row[2]} for row in result]
    # ...close connection...
    return tracking
