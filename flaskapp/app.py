from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

app = Flask(__name__)
app.secret_key = "change-this-to-any-random-string"
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2MB max upload

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            firstname TEXT NOT NULL,
            lastname TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def get_user(username: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT username, firstname, lastname, email, address FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    return row

def verify_login(username: str, password: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT password_hash FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    if not row:
        return False
    return check_password_hash(row[0], password)

@app.route("/")
def register_page():
    return render_template("register.html")

@app.route("/register", methods=["POST"])
def register():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    firstname = request.form.get("firstname", "").strip()
    lastname = request.form.get("lastname", "").strip()
    email = request.form.get("email", "").strip()
    address = request.form.get("address", "").strip()

    if not all([username, password, firstname, lastname, email, address]):
        flash("All fields are required.")
        return redirect(url_for("register_page"))

    pw_hash = generate_password_hash(password)

    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            "INSERT INTO users (username, password_hash, firstname, lastname, email, address) VALUES (?, ?, ?, ?, ?, ?)",
            (username, pw_hash, firstname, lastname, email, address)
        )
        conn.commit()
        conn.close()
    except sqlite3.IntegrityError:
        flash("Username already exists. Pick another one.")
        return redirect(url_for("register_page"))

    # Requirement 4c: redirect to display page
    return redirect(url_for("profile", username=username))

@app.route("/profile/<username>")
def profile(username):
    user = get_user(username)
    if not user:
        return "User not found", 404

    # If they uploaded Limerick, show latest stats if exists
    stats_path = os.path.join(UPLOAD_DIR, f"{username}_latest.txt")
    word_count = None
    can_download = False
    if os.path.exists(stats_path):
        with open(stats_path, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        word_count = len(txt.split())
        can_download = True

    return render_template("profile.html", user=user, word_count=word_count, can_download=can_download)

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    if verify_login(username, password):
        return redirect(url_for("profile", username=username))

    flash("Invalid username or password.")
    return redirect(url_for("login_page"))

@app.route("/upload/<username>", methods=["POST"])
def upload(username):
    # Requirement 4e: upload Limerick.txt, store it, count words, show on profile + download button
    if "file" not in request.files:
        flash("No file provided.")
        return redirect(url_for("profile", username=username))

    f = request.files["file"]
    if f.filename == "":
        flash("No selected file.")
        return redirect(url_for("profile", username=username))

    filename = secure_filename(f.filename)
    save_path = os.path.join(UPLOAD_DIR, f"{username}_latest.txt")
    f.save(save_path)

    # simple validation: encourage Limerick.txt, but still accept other txt files
    flash(f"Uploaded: {filename}")
    return redirect(url_for("profile", username=username))

@app.route("/download/<username>")
def download(username):
    # downloads the stored file
    save_name = f"{username}_latest.txt"
    return send_from_directory(UPLOAD_DIR, save_name, as_attachment=True, download_name="Limerick.txt")

# init database once when loaded
init_db()
