
import os
try:
    from init_db import init_db
    if not os.path.exists("ecommerce.db"):
        init_db()
except Exception as e:
    print("DB init failed:", e)

import math
import sqlite3
import smtplib
from email.message import EmailMessage
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from functools import wraps

# -------------------------
# App Configuration
# -------------------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
DATABASE = "ecommerce.db"
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Email Config (replace with real credentials)
EMAIL_ADDRESS = "your_email@gmail.com"
EMAIL_PASSWORD = "your_app_password"

# -------------------------
# Database Connection
# -------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# -------------------------
# Auth Decorators
# -------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admins only!", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated_function

# -------------------------
# Email Helpers
# -------------------------
def send_order_email(to_email, order_id, items, address):
    try:
        msg = EmailMessage()
        msg["Subject"] = f"Order Confirmation - Order #{order_id}"
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email

        body = f"Thank you for your order!\n\nOrder #{order_id}\nDelivery Address: {address}\n\nItems:\n"
        total = 0
        for item in items:
            body += f"- {item['name']} (x{item['quantity']}) — ${item['price'] * item['quantity']}\n"
            total += item['price'] * item['quantity']
        body += f"\nTotal: ${total}\n\nWe will notify you once your order is shipped."

        msg.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)

        print(f"✅ Order confirmation sent to {to_email}")
    except Exception as e:
        print(f"❌ Email sending failed: {e}")

def send_admin_email(order_id, user_email, address):
    try:
        msg = EmailMessage()
        msg["Subject"] = f"New Order Placed - Order #{order_id}"
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = EMAIL_ADDRESS

        msg.set_content(f"A new order has been placed.\n\nOrder ID: {order_id}\nCustomer: {user_email}\nDelivery Address: {address}")

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)

        print("✅ Admin notified about new order")
    except Exception as e:
        print(f"❌ Admin email failed: {e}")

# -------------------------
# Routes
# -------------------------
@app.route("/")
def index():
    db = get_db()
    query = "SELECT * FROM products WHERE 1=1"
    params = []

    search = request.args.get("search")
    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")

    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    if min_price:
        query += " AND price >= ?"
        params.append(min_price)
    if max_price:
        query += " AND price <= ?"
        params.append(max_price)

    products = db.execute(query, params).fetchall()
    return render_template("index.html", products=products)

# -------------------------
# Authentication
# -------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        role = "user"

        db = get_db()
        try:
            db.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", (name, email, password, role))
            db.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            flash("Login successful!", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid credentials.", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("index"))

# -------------------------
# Product Management (Admin)
# -------------------------
@app.route("/admin/products")
@admin_required
def admin_products():
    db = get_db()
    products = db.execute("SELECT * FROM products").fetchall()
    return render_template("admin_products.html", products=products)

@app.route("/admin/add_product", methods=["GET", "POST"])
@admin_required
def add_product():
    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        price = float(request.form["price"])
        stock = int(request.form["stock"])

        image = request.files["image"]
        filename = None
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        db = get_db()
        db.execute("INSERT INTO products (name, description, price, stock, image) VALUES (?, ?, ?, ?, ?)",
                   (name, description, price, stock, filename))
        db.commit()
        flash("Product added successfully!", "success")
        return redirect(url_for("admin_products"))

    return render_template("add_product.html")

@app.route("/admin/edit_product/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()

    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        price = float(request.form["price"])
        stock = int(request.form["stock"])

        filename = product["image"]
        image = request.files["image"]
        if image and image.filename != "":
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        db.execute("UPDATE products SET name=?, description=?, price=?, stock=?, image=? WHERE id=?",
                   (name, description, price, stock, filename, product_id))
        db.commit()
        flash("Product updated successfully!", "success")
        return redirect(url_for("admin_products"))

    return render_template("edit_product.html", product=product)

@app.route("/admin/delete_product/<int:product_id>")
@admin_required
def delete_product(product_id):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (product_id,))
    db.commit()
    flash("Product deleted successfully!", "info")
    return redirect(url_for("admin_products"))

# -------------------------
# Cart & Orders
# -------------------------
@app.route("/add_to_cart/<int:product_id>")
@login_required
def add_to_cart(product_id):
    db = get_db()
    existing = db.execute("SELECT * FROM cart WHERE user_id=? AND product_id=?", (session["user_id"], product_id)).fetchone()
    if existing:
        db.execute("UPDATE cart SET quantity=quantity+1 WHERE id=?", (existing["id"],))
    else:
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, 1)", (session["user_id"], product_id))
    db.commit()
    flash("Added to cart.", "success")
    return redirect(url_for("index"))

@app.route("/remove_from_cart/<int:product_id>")
@login_required
def remove_from_cart(product_id):
    db = get_db()
    db.execute("DELETE FROM cart WHERE user_id=? AND product_id=?", (session["user_id"], product_id))
    db.commit()
    flash("Item removed from cart", "success")
    return redirect(url_for("cart"))


@app.route("/cart")
@login_required
def cart():
    db = get_db()
    items = db.execute("SELECT c.id, p.name, p.price, c.quantity FROM cart c JOIN products p ON c.product_id=p.id WHERE c.user_id=?",
                       (session["user_id"],)).fetchall()
    total = sum(item["price"] * item["quantity"] for item in items)
    return render_template("cart.html", items=items, total=total)

@app.route("/place_order", methods=["POST"])
@login_required
def place_order():
    address = request.form["address"]

    db = get_db()
    cur = db.cursor()
    cur.execute("INSERT INTO orders (user_id, address, status) VALUES (?, ?, ?)", (session["user_id"], address, "Pending"))
    order_id = cur.lastrowid

    cart_items = db.execute("SELECT c.product_id, c.quantity, p.name, p.price FROM cart c JOIN products p ON c.product_id=p.id WHERE c.user_id=?",
                            (session["user_id"],)).fetchall()

    for item in cart_items:
        cur.execute("INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
                    (order_id, item["product_id"], item["quantity"]))

    db.execute("DELETE FROM cart WHERE user_id=?", (session["user_id"],))
    db.commit()

    user = db.execute("SELECT email FROM users WHERE id=?", (session["user_id"],)).fetchone()
    send_order_email(user["email"], order_id, cart_items, address)
    send_admin_email(order_id, user["email"], address)

    flash("Order placed successfully! Confirmation sent via email.", "success")
    return redirect(url_for("my_orders"))

# -------------------------
# My Orders (User)
# -------------------------
@app.route("/my_orders")
@login_required
def my_orders():
    db = get_db()
    page = int(request.args.get("page", 1))
    per_page = 5
    offset = (page - 1) * per_page

    total_orders = db.execute("SELECT COUNT(*) as count FROM orders WHERE user_id=?", (session["user_id"],)).fetchone()["count"]
    total_pages = math.ceil(total_orders / per_page)

    orders = db.execute("SELECT id, address, status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                        (session["user_id"], per_page, offset)).fetchall()

    orders_with_items = []
    for order in orders:
        items = db.execute("SELECT p.name, p.price, oi.quantity FROM order_items oi JOIN products p ON oi.product_id=p.id WHERE oi.order_id=?",
                           (order["id"],)).fetchall()
        total = sum(item["price"] * item["quantity"] for item in items)
        orders_with_items.append({"id": order["id"], "address": order["address"], "status": order["status"], "items": items, "total": total})

    return render_template("my_orders.html", orders=orders_with_items, page=page, total_pages=total_pages)

# -------------------------
# Admin Orders
# -------------------------
@app.route("/admin/orders")
@admin_required
def admin_orders():
    db = get_db()
    orders = db.execute("SELECT o.id, u.name, u.email, o.address, o.status FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.id DESC").fetchall()
    return render_template("admin_orders.html", orders=orders)

@app.route("/admin/update_order/<int:order_id>", methods=["POST"])
@admin_required
def update_order(order_id):
    status = request.form["status"]
    db = get_db()
    db.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    db.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("admin_orders"))

# -------------------------
# Run
# -------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
