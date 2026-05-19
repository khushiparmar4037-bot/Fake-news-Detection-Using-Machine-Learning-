import sqlite3
import hashlib

email = "your_email@gmail.com"
new_password = "1234"

new_hash = hashlib.sha256(new_password.encode()).hexdigest()

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("""
UPDATE users 
SET password=? 
WHERE email=?
""", (new_hash, email))

conn.commit()
conn.close()

print("Password Reset Done ✅")