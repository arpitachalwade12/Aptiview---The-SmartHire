# app.py
# FULL COMPLETE ONLINE EXAM SYSTEM
# Includes:
# Login / Register
# Webcam registration photo
# Admin approval / block
# User dashboard
# Questions fetch in exam page
# Radio button exam
# Result save
# Reports
# Upload CSV/Excel preview
# Live monitoring

from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
import os
import base64
from datetime import datetime
import pandas as pd

app = Flask(__name__)
app.secret_key = "secret123"

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
# =====================================================
# DATABASE
# =====================================================

db = mysql.connector.connect(
    host="localhost",
    port=3307,
    user="root",
    password="",
    database="online_exam"
)

# =====================================================
# FOLDER
# =====================================================

UPLOAD_FOLDER = "static/user_photos"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# =====================================================
# MEMORY
# =====================================================

live_users = {}
admin_actions = {}
preview_questions = []

# =====================================================
# HOME
# =====================================================

@app.route('/')
def home():
    return render_template("index.html")


# =====================================================
# REGISTER PAGE
# =====================================================

@app.route('/register')
def register():
    return render_template("register.html")

# LOGIN PAGE
@app.route('/login')
def login():
    return render_template("login.html")
# =====================================================
# SAVE USER
# =====================================================

@app.route('/save_user', methods=['POST'])
def save_user():

    data = request.form

    name = data['name']
    email = data['email']
    mobile = data['mobile']
    password = data['password']
    course = data['course']
    photo = data['photo']

    cur = db.cursor()

    cur.execute("SELECT * FROM users WHERE email=%s",(email,))
    old = cur.fetchone()

    if old:
        return "<script>alert('Email Already Registered');window.location='/register'</script>"

    photo_path = ""

    if photo != "":
        header, encoded = photo.split(",",1)

        filename = "user_" + datetime.now().strftime("%Y%m%d%H%M%S") + ".png"
        filepath = os.path.join(UPLOAD_FOLDER, filename)

        with open(filepath,"wb") as f:
            f.write(base64.b64decode(encoded))

        photo_path = filepath.replace("\\","/")

    cur.execute("""
    INSERT INTO users
    (name,email,mobile,password,course,photo,status)
    VALUES(%s,%s,%s,%s,%s,%s,%s)
    """,(
        name,email,mobile,password,course,photo_path,"pending"
    ))

    db.commit()

    return "<script>alert('Registration Successful');window.location='/'</script>"


# =====================================================
# LOGIN
# =====================================================

@app.route('/login_user', methods=['POST'])
def login_user():

    email = request.form['email']
    password = request.form['password']

    cur = db.cursor()

    cur.execute(
        "SELECT * FROM users WHERE email=%s AND password=%s",
        (email,password)
    )

    user = cur.fetchone()

    if user:

        if user[7] == "pending":
            return "<script>alert('Wait For Admin Approval');window.location='/'</script>"

        if user[7] == "blocked":
            return "<script>alert('Blocked By Admin');window.location='/'</script>"

        session['user_id'] = user[0]
        session['user_name'] = user[1]

        return redirect('/dashboard')

    return "<script>alert('Invalid Login');window.location='/'</script>"


# =====================================================
# USER DASHBOARD
# =====================================================

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/')

    return render_template(
        "dashboard.html",
        name=session['user_name']
    )


# =====================================================
# EXAM PAGE
# =====================================================

@app.route('/exam/<subject>')
def exam(subject):

    if 'user_id' not in session:
        return redirect('/')

    uid = session['user_id']

    live_users[uid] = {
        "id": uid,
        "name": session['user_name'],
        "subject": subject,
        "frame": ""
    }

    admin_actions[uid] = ""

    cur = db.cursor()

    # fetch all questions of selected subject
    cur.execute("""
        SELECT id,subject,question,op1,op2,op3,op4,answer
        FROM questions
        WHERE subject=%s
    """,(subject,))

    questions = cur.fetchall()

    return render_template(
        "exam.html",
        subject=subject,
        questions=questions
    )

# =====================================================
# LIVE FRAME
# =====================================================

@app.route('/check_frame', methods=['POST'])
def check_frame():

    if 'user_id' not in session:
        return jsonify({"status":"logout"})

    uid = session['user_id']

    if uid in admin_actions:

        if admin_actions[uid] == "alert":
            admin_actions[uid] = ""
            return jsonify({
                "status":"alert",
                "message":"Admin Warning!"
            })

        if admin_actions[uid] == "block":

            admin_actions[uid] = ""

            cur = db.cursor()
            cur.execute(
                "UPDATE users SET status='blocked' WHERE id=%s",
                (uid,)
            )
            db.commit()

            if uid in live_users:
                del live_users[uid]

            return jsonify({"status":"blocked"})

    img = request.form['image']

    if uid in live_users:
        live_users[uid]["frame"] = img

    return jsonify({"status":"ok"})


# =====================================================
# SAVE RESULT
# =====================================================

@app.route('/save_result', methods=['POST'])
def save_result():

    if 'user_id' not in session:
        return "login required"

    uid = session['user_id']

    cur = db.cursor()

    # fetch latest username
    cur.execute(
        "SELECT name FROM users WHERE id=%s",
        (uid,)
    )

    user_data = cur.fetchone()
    name = user_data[0]

    subject = request.form['subject']
    score = request.form['score']
    total = request.form['total']
    status = request.form['status']

    cur.execute("""
    INSERT INTO reports
    (user_id,name,subject,score,total,status)
    VALUES(%s,%s,%s,%s,%s,%s)
    """,(
        uid,name,subject,score,total,status
    ))

    db.commit()

    return "saved"


# =====================================================
# ADMIN
# =====================================================

@app.route('/admin')
def admin():

    return render_template("admin_login.html")


# =====================================================
# ADMIN LOGIN VALIDATION
# =====================================================

@app.route('/admin_login', methods=['POST'])
def admin_login():

    email = request.form['email']
    password = request.form['password']

    cur = db.cursor()

    cur.execute("""
        SELECT * FROM users
        WHERE email=%s AND password=%s
    """,(email,password))

    admin = cur.fetchone()

    if admin:

        # status column should contain 'admin'
        if admin[7] != "admin":
            return """
            <script>
            alert('Not Authorized As Admin');
            window.location='/admin';
            </script>
            """

        session['admin_id'] = admin[0]
        session['admin_name'] = admin[1]

        return redirect('/admin_dashboard')

    return """
    <script>
    alert('Invalid Admin Login');
    window.location='/admin';
    </script>
    """
# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.route('/admin_dashboard')
def admin_dashboard():

    if 'admin_id' not in session:
        return redirect('/admin')

    cur = db.cursor()
    cur.execute("SELECT * FROM users")

    users = cur.fetchall()

    return render_template(
        "admin.html",
        users=users
    )

# =====================================================
# LIVE SECTION
# =====================================================

@app.route('/admin_live')
def admin_live():

    if 'admin_id' not in session:
        return "Access Denied"

    return render_template(
        "live_monitor.html",
        live_users=list(live_users.values())
    )


# =====================================================
# APPROVE USER
# =====================================================

@app.route('/approve/<id>')
def approve(id):

    if 'admin_id' not in session:
        return redirect('/admin')

    cur = db.cursor()

    cur.execute(
        "UPDATE users SET status='approved' WHERE id=%s",
        (id,)
    )

    db.commit()

    return redirect('/admin_dashboard')

# =====================================================
# BLOCK USER
# =====================================================

@app.route('/block/<id>')
def block(id):

    if 'admin_id' not in session:
        return redirect('/admin')

    cur = db.cursor()

    cur.execute(
        "UPDATE users SET status='blocked' WHERE id=%s",
        (id,)
    )

    db.commit()

    return redirect('/admin_dashboard')

# =====================================================
# ALERT USER
# =====================================================

@app.route('/alert_user/<id>')
def alert_user(id):

    admin_actions[int(id)] = "alert"
    return "ok"


# =====================================================
# UPLOAD QUESTIONS
# =====================================================

@app.route('/upload_questions', methods=['POST'])
def upload_questions():

    global preview_questions
    preview_questions = []

    subject = request.form['subject']
    file = request.files['file']

    if file.filename == "":
        return "<script>alert('Select File');window.location='/admin'</script>"

    filename = file.filename.lower()

    try:

        if filename.endswith(".csv"):
            df = pd.read_csv(file)

        elif filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(file)

        else:
            return "<script>alert('Only CSV / Excel');window.location='/admin'</script>"

        df = df.dropna(how='all')

        for i,row in df.iterrows():

            preview_questions.append({
                "subject":subject,
                "question":str(row.iloc[0]),
                "op1":str(row.iloc[1]),
                "op2":str(row.iloc[2]),
                "op3":str(row.iloc[3]),
                "op4":str(row.iloc[4]),
                "answer":str(row.iloc[5])
            })

        return render_template(
            "preview_questions.html",
            rows=preview_questions,
            subject=subject
        )

    except Exception as e:
        return str(e)


# =====================================================
# CONFIRM SAVE QUESTIONS
# =====================================================

@app.route('/confirm_upload', methods=['POST'])
def confirm_upload():

    cur = db.cursor()

    total = len(request.form.getlist("question[]"))

    for i in range(total):

        subject = request.form.getlist("subject[]")[i]
        question = request.form.getlist("question[]")[i]
        op1 = request.form.getlist("op1[]")[i]
        op2 = request.form.getlist("op2[]")[i]
        op3 = request.form.getlist("op3[]")[i]
        op4 = request.form.getlist("op4[]")[i]
        answer = request.form.getlist("answer[]")[i]

        cur.execute("""
        INSERT INTO questions
        (subject,question,op1,op2,op3,op4,answer)
        VALUES(%s,%s,%s,%s,%s,%s,%s)
        """,(
            subject,question,op1,op2,op3,op4,answer
        ))

    db.commit()

    return "<script>alert('Questions Saved');window.location='/admin'</script>"


# =====================================================
# MANAGE QUESTIONS
# =====================================================

@app.route('/manage_questions')
def manage_questions():

    cur = db.cursor()
    cur.execute("SELECT * FROM questions")
    rows = cur.fetchall()

    return render_template(
        "manage_questions.html",
        rows=rows
    )


# =====================================================
# DELETE QUESTION
# =====================================================

@app.route('/delete_question/<id>')
def delete_question(id):

    cur = db.cursor()
    cur.execute(
        "DELETE FROM questions WHERE id=%s",
        (id,)
    )
    db.commit()

    return redirect('/manage_questions')


# =====================================================
# REPORTS
# =====================================================

@app.route('/reports')
def reports():

    if 'admin_id' not in session:
        return redirect('/admin')

    cur = db.cursor()

    cur.execute("""
        SELECT * FROM reports
        ORDER BY id DESC
    """)

    rows = cur.fetchall()

    return render_template(
        "reports.html",
        rows=rows
    )
# =====================================================
# STUDENT REPORT
# =====================================================

@app.route('/student_report/<id>')
def student_report(id):

    if 'admin_id' not in session:
        return redirect('/admin')

    cur = db.cursor()

    cur.execute(
        "SELECT * FROM reports WHERE user_id=%s ORDER BY id DESC",
        (id,)
    )

    rows = cur.fetchall()

    return render_template(
        "student_report.html",
        rows=rows
    )

# =====================================================
# LOGOUT
# =====================================================

@app.route('/logout')
def logout():

    if 'user_id' in session:
        uid = session['user_id']

        if uid in live_users:
            del live_users[uid]

    session.clear()

    return redirect('/')


# =====================================================
# RUN
# =====================================================

if __name__ == "__main__":
    app.run(debug=True)