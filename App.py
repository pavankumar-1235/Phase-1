from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "supersecretkey"  # required for sessions

# Folder for profile pictures
UPLOAD_FOLDER = "static/profile_pics"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            profile_pic TEXT DEFAULT 'default.png'
        )
    """)
    conn.commit()
    conn.close()
    print("Database checked/created successfully")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------- SIGNUP ROUTE ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=? OR email=?", (username, email))
        existing_user = cursor.fetchone()

        if existing_user:
            conn.close()
            return "⚠️ Username or Email already exists! Please try another."

        cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", 
                       (username, email, password))
        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


# ---------- ROUTES ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = {
                "id": user[0],
                "username": user[1],
                "email": user[2],
                "password": user[3],
                "profile_pic": user[4] if len(user) > 4 else "default.png"
            }
            return redirect(url_for("index"))
        else:
            return "❌ Invalid username or password! Please try again."

    return render_template("login.html")


@app.route("/donation")
def donation():
    return render_template("Dlist.html")


@app.route("/requests")
def requests():
    return render_template("Rlist.html")


# ---------- ACCOUNT PAGE ----------
@app.route("/account", methods=["GET", "POST"])
def account():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        if "profile_pic" not in request.files:
            flash("No file selected!", "danger")
            return redirect(url_for("account"))

        file = request.files["profile_pic"]
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)

            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET profile_pic=? WHERE id=?", (filename, session["user"]["id"]))
            conn.commit()
            conn.close()

            session["user"]["profile_pic"] = filename
            flash("Profile picture updated!", "success")
            return redirect(url_for("account"))

    return render_template("account.html", user=session["user"])


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("You have been logged out!", "info")
    return redirect(url_for("login"))


# ---------- RUN APP ----------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)