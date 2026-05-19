import sqlite3
import hashlib

conn = sqlite3.connect("database.db")
cur = conn.cursor()

# 🔥 SEE USERS
cur.execute("SELECT * FROM users")
print(cur.fetchall())

# 🔥 RESET PASSWORD (CHANGE EMAIL HERE)
email = "yourmail@gmail.com"
new_password = hashlib.sha256("12345".encode()).hexdigest()

cur.execute("UPDATE users SET password=? WHERE email=?", (new_password, email))

conn.commit()
conn.close()

print("Password reset done!")