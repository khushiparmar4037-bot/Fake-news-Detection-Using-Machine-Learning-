from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import pickle
import hashlib
import os
import whisper

app = Flask(__name__)
app.secret_key = "secret123"


# ---------------- WHISPER MODEL ----------------
print("⏳ Loading Whisper Model...")
model_voice = whisper.load_model("base")
print("✅ Whisper Model Loaded")


# ---------------- FAKE NEWS MODEL ----------------
MODEL_LOADED = False

if os.path.exists("model.pkl") and os.path.exists("vectorizer.pkl"):

    model = pickle.load(open("model.pkl", "rb"))
    vectorizer = pickle.load(open("vectorizer.pkl", "rb"))

    MODEL_LOADED = True
    print("✅ Fake News Model Loaded")

else:
    print("❌ Fake News Model Not Loaded")


# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- INIT DB ----------------
def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        news TEXT,
        result TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS contact (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        message TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- LOGIN CHECK ----------------
def is_logged_in():
    return "user" in session


# ---------------- HOME ----------------
@app.route("/")
def home():
    if not is_logged_in():
        return redirect("/login")
    return render_template("home.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        email = request.form["email"]
        password = hashlib.sha256(request.form["password"].encode()).hexdigest()

        conn = get_db()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
        user = cur.fetchone()

        conn.close()

        if user:
            session["user"] = email
            return redirect("/")
        else:
            error = "Invalid Login ❌"

    return render_template("login.html", error=error)


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():

    msg = None

    if request.method == "POST":

        email = request.form["email"]
        password = hashlib.sha256(request.form["password"].encode()).hexdigest()

        conn = get_db()
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO users (email,password) VALUES (?,?)", (email, password))
            conn.commit()
            session["user"] = email
            return redirect("/")
        except:
            msg = "User already exists ❌"

    return render_template("register.html", msg=msg)


# ---------------- VOICE TO TEXT ----------------
@app.route('/voice-to-text', methods=['POST'])
def voice_to_text():

    try:
        audio = request.files['audio']
        path = "temp_audio.webm"

        audio.save(path)

        result = model_voice.transcribe(path, fp16=False)
        text = result['text'].strip()

        if os.path.exists(path):
            os.remove(path)

        return jsonify({"text": text})

    except Exception as e:
        return jsonify({"text": "", "error": str(e)})


# ---------------- PREDICT ----------------
@app.route("/predict", methods=["POST"])
def predict():

    if not is_logged_in():
        return redirect("/login")

    news = request.form.get("news", "").strip()
    news_clean = news.lower().strip()

    confidence = 0
    prediction = "Uncertain ⚠"

    if MODEL_LOADED:

        vec = vectorizer.transform([news_clean])
        prob = model.predict_proba(vec)[0]

        fake_prob = prob[0]
        real_prob = prob[1]

        confidence = round(max(prob) * 100, 2)

        if real_prob >= fake_prob:
            prediction = "Real News ✅"
        else:
            prediction = "Fake News ❌"

    else:
        prediction = "Fake News ❌" if "fake" in news_clean else "Real News ✅"
        confidence = 60

    # SAVE HISTORY
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO history(news,result) VALUES (?,?)",
        (news, f"{prediction} | {confidence}%")
    )

    conn.commit()
    conn.close()

    session["prediction"] = prediction
    session["confidence"] = confidence
    session["news_text"] = news

    return redirect("/detect")


# ---------------- DETECT ----------------
@app.route("/detect")
def detect():
    if not is_logged_in():
        return redirect("/login")

    return render_template(
        "detect.html",
        prediction=session.get("prediction"),
        confidence=session.get("confidence"),
        news=session.get("news_text")
    )


# ---------------- HISTORY ----------------
@app.route("/history")
def history():

    if not is_logged_in():
        return redirect("/login")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM history ORDER BY id DESC")
    data = cur.fetchall()

    conn.close()

    return render_template("history.html", data=data)


# ---------------- DELETE HISTORY ----------------
@app.route("/delete_history/<int:id>")
def delete_history(id):

    if not is_logged_in():
        return redirect("/login")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM history WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/history")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    if not is_logged_in():
        return redirect("/login")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM history")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE result LIKE '%Fake%'")
    fake = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE result LIKE '%Real%'")
    real = cur.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_news=total,
        fake_news=fake,
        real_news=real
    )


# ---------------- CONTACT ----------------
@app.route("/contact", methods=["GET", "POST"])
def contact():

    if not is_logged_in():
        return redirect("/login")

    msg = None

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        message = request.form["message"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("INSERT INTO contact(name,email,message) VALUES (?,?,?)",
                    (name, email, message))

        conn.commit()
        conn.close()

        msg = "Message Sent ✅"

    return render_template("contact.html", msg=msg)


# ---------------- ADMIN CONTACT ----------------
@app.route("/admin_contact")
def admin_contact():

    if not is_logged_in():
        return redirect("/login")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM contact ORDER BY id DESC")
    data = cur.fetchall()

    conn.close()

    return render_template("admin_contact.html", data=data)


# ---------------- DELETE CONTACT ----------------
@app.route("/delete_contact/<int:id>")
def delete_contact(id):

    if not is_logged_in():
        return redirect("/login")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM contact WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin_contact")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)