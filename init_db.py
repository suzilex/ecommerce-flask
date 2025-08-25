
import sqlite3
from werkzeug.security import generate_password_hash

def init_db():
    conn = sqlite3.connect("ecommerce.db")
    cursor = conn.cursor()

    # Run schema.sql
    with open("schema.sql", "r") as f:
        cursor.executescript(f.read())

    # Run seed.sql
    with open("seed.sql", "r") as f:
        cursor.executescript(f.read())

    # ✅ Check if admin already exists
    cursor.execute("SELECT * FROM users WHERE email = ?", ("admin@example.com",))
    if not cursor.fetchone():
        admin_password = generate_password_hash("admin123")
        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("Admin", "admin@example.com", admin_password, "admin")
        )
        print("Admin user created ✅")
    else:
        print("Admin user already exists ✅")

    conn.commit()
    conn.close()
    print("Database initialized successfully!")

if __name__ == "__main__":
    init_db()
