import os
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(file))

app = Flask(
name,
template_folder=os.path.join(BASE_DIR, "templates"),
static_folder=os.path.join(BASE_DIR, "..", "static")
)

app.secret_key = "lifelink_secret_key"

# ---------------- DATABASE SETUP ----------------

def create_tables():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS donors (
        donor_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        age INTEGER,
        gender TEXT,
        blood_group TEXT,
        phone TEXT,
        email TEXT UNIQUE,
        password TEXT,
        city TEXT,
        available TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS hospitals (
        hospital_id INTEGER PRIMARY KEY AUTOINCREMENT,
        hospital_name TEXT NOT NULL,
        email TEXT UNIQUE,
        password TEXT,
        phone TEXT,
        city TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS blood_requests (
        request_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT,
        blood_group TEXT,
        units_needed INTEGER,
        hospital_name TEXT,
        city TEXT,
        contact_number TEXT,
        status TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    cursor.execute("""
    INSERT OR IGNORE INTO admin (username, password)
    VALUES ('admin', 'admin123')
    """)

    conn.commit()
    conn.close()

import os

def get_connection():
    db_path = os.path.abspath("lifelink.db")
    print("DATABASE FUNCTION CALLED")
    print("Using Database:", db_path)
    return sqlite3.connect(db_path)
    


# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- DONOR REGISTER ----------------
@app.route("/donor_register", methods=["GET", "POST"])
def donor_register():

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
            INSERT INTO donors
            (full_name, age, gender, blood_group, phone, email, password, city, available)
            VALUES (?,?,?,?,?,?,?,?,?)
            """,(
                request.form["full_name"],
                request.form["age"],
                request.form["gender"],
                request.form["blood_group"],
                request.form["phone"],
                request.form["email"],
                request.form["password"],
                request.form["city"],
                "Yes"
            ))

            conn.commit()
            conn.close()

            session["success"] = "✅ Donor Registered Successfully! Please login."
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            conn.close()
            return "Email already exists!"

    return render_template("donor_register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method=="POST":

        conn=get_connection()
        cursor=conn.cursor()

        cursor.execute(
            "SELECT full_name FROM donors WHERE email=? AND password=?",
            (request.form["email"],request.form["password"])
        )

        user=cursor.fetchone()

        conn.close()

        if user:
            session["user"]=user[0]
            return redirect(url_for("dashboard"))

        return "Invalid Email or Password"

    success = session.pop("success", None)
    return render_template("login.html", success=success)


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("dashboard.html",name=session["user"])


# ---------------- SEARCH DONOR ----------------
@app.route("/search",methods=["GET","POST"])
def search():

    donors=[]

    if request.method=="POST":

        conn=get_connection()
        cursor=conn.cursor()

        cursor.execute("""
        SELECT full_name, age, blood_group, phone, city
        FROM donors
        WHERE blood_group=?
        AND city LIKE ?
        AND available='Yes'
        """,(request.form["blood_group"],
         "%" + request.form["city"] + "%"
        ))

        donors=cursor.fetchall()

        conn.close()

    return render_template("search.html",donors=donors)

# ---------------- EMERGENCY REQUEST ----------------

@app.route("/emergency", methods=["GET", "POST"])
def emergency():

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        # Save emergency request
        cursor.execute("""
        INSERT INTO blood_requests
        (patient_name, blood_group, units_needed,
         hospital_name, city, contact_number, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form["patient_name"],
            request.form["blood_group"],
            request.form["units_needed"],
            request.form["hospital_name"],
            request.form["city"],
            request.form["contact_number"],
            "Pending"
        ))

        conn.commit()

        # Find matching available donors
        cursor.execute("""
        SELECT full_name, age, blood_group, phone, city
        FROM donors
        WHERE blood_group = ?
        AND city LIKE ?
        AND available = 'Yes'
        """, (
            request.form["blood_group"],
            "%" + request.form["city"] + "%"
        ))

        matching_donors = cursor.fetchall()

        conn.close()

        return render_template(
            "matching_donors.html",
            donors=matching_donors,
            blood_group=request.form["blood_group"],
            city=request.form["city"],
            patient_name=request.form["patient_name"]
        )

    return render_template("emergency_request.html")
        
# ---------------- VIEW BLOOD REQUESTS ----------------

@app.route("/blood_requests")
def blood_requests():

    # ================= ADMIN ACCESS =================

    if "admin" in session:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT request_id,
               patient_name,
               blood_group,
               units_needed,
               hospital_name,
               city,
               contact_number,
               status
        FROM blood_requests
        """)

        requests = cursor.fetchall()

        conn.close()

        return render_template(
            "blood_requests.html",
            requests=requests,
            user_type="admin"
        )


    # ================= HOSPITAL ACCESS =================

    if "hospital" in session:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT request_id,
               patient_name,
               blood_group,
               units_needed,
               hospital_name,
               city,
               contact_number,
               status
        FROM blood_requests
        WHERE hospital_name = ?
        """, (session["hospital"],))

        requests = cursor.fetchall()

        conn.close()

        return render_template(
            "blood_requests.html",
            requests=requests,
            user_type="hospital"
        )


    # ================= DONOR ACCESS =================

    if "user" in session:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT request_id,
               patient_name,
               blood_group,
               units_needed,
               hospital_name,
               city,
               contact_number,
               status
        FROM blood_requests
        """)

        requests = cursor.fetchall()

        conn.close()

        return render_template(
            "blood_requests.html",
            requests=requests,
            user_type="donor"
        )


    # ================= NOT LOGGED IN =================

    return redirect(url_for("login"))


# ---------------- ACCEPT BLOOD REQUEST ----------------

@app.route("/donate/<int:request_id>")
def donate(request_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE blood_requests
    SET status = ?
    WHERE request_id = ?
    """, ("Accepted", request_id))

    conn.commit()
    conn.close()

    return redirect(url_for("blood_requests"))

# ---------------- COMPLETE BLOOD DONATION ----------------

@app.route("/complete_donation/<int:request_id>")
def complete_donation(request_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE blood_requests
    SET status = ?
    WHERE request_id = ?
    AND status = ?
    """, ("Completed", request_id, "Accepted"))

    conn.commit()
    conn.close()

    return redirect(url_for("blood_requests"))

# ---------------- MY PROFILE ----------------
@app.route("/profile")
def profile():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT full_name,
           age,
           gender,
           blood_group,
           phone,
           email,
           city,
           available
    FROM donors
    WHERE full_name=?
    """, (session["user"],))

    donor = cursor.fetchone()

    conn.close()

    return render_template("profile.html", donor=donor)

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        cursor.execute("""
        UPDATE donors
        SET phone=?,
            city=?,
            available=?
        WHERE full_name=?
        """,(
            request.form["phone"],
            request.form["city"],
            request.form["available"],
            session["user"]
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("profile"))

    cursor.execute("""
    SELECT phone, city, available
    FROM donors
    WHERE full_name=?
    """,(session["user"],))

    donor = cursor.fetchone()

    conn.close()

    return render_template("edit_profile.html", donor=donor)

# ---------------- HOSPITAL REGISTER ----------------
@app.route("/hospital_register", methods=["GET", "POST"])
def hospital_register():

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
            INSERT INTO hospitals
            (hospital_name, email, password, phone, city)
            VALUES (?, ?, ?, ?, ?)
            """, (
                request.form["hospital_name"],
                request.form["email"],
                request.form["password"],
                request.form["phone"],
                request.form["city"]
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("hospital_login"))

        except sqlite3.IntegrityError:
            conn.close()
            return "Hospital email already exists!"

    return render_template("hospital_register.html")

# ---------------- HOSPITAL LOGIN ----------------

@app.route("/hospital_login", methods=["GET", "POST"])
def hospital_login():

    if request.method == "POST":

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT hospital_name
        FROM hospitals
        WHERE email = ? AND password = ?
        """, (
            request.form["email"],
            request.form["password"]
        ))

        hospital = cursor.fetchone()

        conn.close()

        if hospital:
            session["hospital"] = hospital[0]
            return redirect(url_for("hospital_dashboard"))

        return "Invalid Hospital Email or Password"

    return render_template("hospital_login.html")

# ---------------- HOSPITAL DASHBOARD ----------------

@app.route("/hospital_dashboard")
def hospital_dashboard():

    if "hospital" not in session:
        return redirect(url_for("hospital_login"))

    return render_template(
        "hospital_dashboard.html",
        hospital=session["hospital"]
    )
  
# ---------------- ADMIN LOGIN ----------------
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM admin
        WHERE username=? AND password=?
        """, (username, password))

        admin = cursor.fetchone()

        conn.close()

        if admin:
            session["admin"] = username
            return redirect(url_for("admin_dashboard"))

        return "Invalid Username or Password"

    return render_template("admin_login.html")

# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin_dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM donors")
    total_donors = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM hospitals")
    total_hospitals = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM blood_requests")
    total_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM blood_requests WHERE status='Accepted'")
    total_donations = cursor.fetchone()[0]


    cursor.execute("""
    SELECT blood_group, COUNT(*)
    FROM donors
    GROUP BY blood_group
    """)

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_donors=total_donors,
        total_hospitals=total_hospitals,
        total_requests=total_requests,
        total_donations=total_donations
    )

# ---------------- VIEW DONORS ----------------
@app.route("/view_donors")
def view_donors():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT donor_id,
           full_name,
           blood_group,
           phone,
           city
    FROM donors
    """)

    donors = cursor.fetchall()

    conn.close()

    return render_template("view_donors.html", donors=donors)

# ---------------- VIEW ALL HOSPITALS ----------------
@app.route("/view_hospitals")
def view_hospitals():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT hospital_name, email, phone, city
    FROM hospitals
    """)

    hospitals = cursor.fetchall()

    conn.close()

    return render_template("view_hospitals.html", hospitals=hospitals)

# ---------------- DELETE DONOR ----------------
@app.route("/delete/<int:donor_id>")
def delete_donor(donor_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM donors WHERE donor_id=?", (donor_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("view_donors"))

   
        # ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__=="__main__":
    create_tables()
    app.run(debug=True)