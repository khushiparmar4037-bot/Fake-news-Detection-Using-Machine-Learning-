import sqlite3

DB_NAME = "database.db"


# -----------------------------
# CONNECT DATABASE
# -----------------------------
def connect_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------------
# INIT DB (CLEAN + SAFE)
# -----------------------------
def init_db():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        news TEXT NOT NULL,
        result TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


# -----------------------------
# INSERT DATA (FIXED)
# -----------------------------
def insert_history(news, result):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO history (news, result)
        VALUES (?, ?)
    """, (news, result))

    conn.commit()
    conn.close()


# -----------------------------
# GET HISTORY
# -----------------------------
def get_history():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, news, result, created_at
        FROM history
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows