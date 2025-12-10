from flask import Flask, render_template, request, redirect, session, url_for, flash
from models import db, User, Product, Cart, CartItem, Sale
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import re
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

# -------------------------------
# DB Setup & Preload Data
# -------------------------------
with app.app_context():
    db.create_all()

    # Create admin if not exist
    admin_user = User.query.filter_by(username="admin").first()
    if not admin_user:
        admin_user = User(
            username="admin",
            email="admin@gmail.com", 
            password_hash=generate_password_hash("admin123"),
            is_admin=True
        )
        db.session.add(admin_user)
        db.session.commit()

def preload_products():
    admin_user = User.query.filter_by(email="admin@gmail.com").first()
    if not admin_user:
        return
    admin_id = admin_user.id

    if not Product.query.first():
        products = [
            Product(name="Laptop", price=75000, stock=50, image_url="images/laptop1.jpg", image_url2="images/laptop2.jpg", description="High-performance laptop.", user_id=admin_id),
            Product(name="Smartphone S20", price=35000, stock=50, image_url="images/smartphone1.jpg", image_url2="images/smartphone2.jpg", description="Sleek design.", user_id=admin_id),
            Product(name="Wireless Headphones", price=5000, stock=50, image_url="images/headphones1.jpg", description="Noise-canceling.", user_id=admin_id),
            Product(name="Bluetooth Speaker", price=3000, stock=50, image_url="images/speaker1.jpg", image_url2="images/speaker2.jpg", description="Portable speaker.", user_id=admin_id),
            Product(name="Smartwatch", price=8000, stock=50, image_url="images/smartwatch1.jpg", image_url2="images/smartwatch2.jpg", description="Smart watch.", user_id=admin_id),
            Product(name="Tablet Pro", price=22000, stock=50, image_url="images/tablet1.jpg", image_url2="images/tablet2.jpg", description="Tablet device.", user_id=admin_id),
            Product(name="Smart TV", price=40000, stock=50, image_url="images/tv1.jpg", image_url2="images/tv2.jpg", description="Smart TV.", user_id=admin_id),
            Product(name="Digital Camera", price=25000, stock=50, image_url="images/camera1.jpg", image_url2="images/camera2.jpg", description="Digital Camera.", user_id=admin_id),
            Product(name="Gaming Console", price=45000, stock=50, image_url="images/console1.jpg", image_url2="images/console2.jpg", description="High-end gaming console.", user_id=admin_id),
            Product(name="Laptop Sleeve", price=1200, stock=50, image_url="images/sleeve1.jpg", image_url2="images/sleeve2.jpg", description="Protective laptop sleeve.", user_id=admin_id)
        ]
        db.session.add_all(products)
        db.session.commit()
        print("Products added successfully!")

with app.app_context():
    preload_products()

# -------------------------------
# Helper decorators
# -------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            flash("Please login first.", "error")
            return redirect(url_for("login"))
        user = User.query.get(user_id)
        if not user or not user.is_admin:
            flash("Admin access required.", "error")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated_function

# ---------------------------
# AUTH ROUTES
# ---------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        # Username validation (alphabets only)
        if not re.match("^[A-Za-z]+$", username):
            flash("Username must contain only alphabets.", "error")
            return redirect(url_for("signup"))

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "error")
            return redirect(url_for("signup"))

        # Hash password
        hashed_pw = generate_password_hash(password)

        # Create new user
        new_user = User(username=username, email=email, password_hash=hashed_pw)
        db.session.add(new_user)
        db.session.commit()

        flash("Signup successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            # ✅ Check if user is active
            if not user.is_active:
                flash("Your account is inactive. Please contact the admin.", "error")
                return redirect(url_for("login"))

            # ✅ Create session for active user
            session["user_id"] = user.id
            session["username"] = user.username

            flash("Login successful!", "success")

            # ✅ Redirect based on user type
            if user.is_admin:
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("dashboard"))

        else:
            flash("Invalid username or password.", "error")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("login"))


# ---------------------------
# HOME / DASHBOARD ROUTES
# ---------------------------
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('home.html')

@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    sales = Sale.query.filter_by(user_id=user.id).order_by(Sale.sale_date.desc()).all()
    return render_template('dashboard.html', user=user, sales=sales)


@app.route("/admin")
@admin_required
def admin_dashboard():
    users = User.query.all()
    products = Product.query.all()
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template("admin_dashboard.html", users=users, products=products, sales=sales)

@app.route("/toggle_user/<int:user_id>")
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    flash(f"User {user.username} status updated.", "success")
    return redirect(url_for("admin_dashboard"))

# ---------------------------
# SHOP & CART
# ---------------------------
@app.route('/shop')
def shop():
    query = request.args.get('q', '')
    if query:
        products = Product.query.filter(
            (Product.name.ilike(f"%{query}%")) | 
            (Product.description.ilike(f"%{query}%"))
        ).all()
    else:
        products = Product.query.all()
    return render_template('shop.html', products=products)

@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    user_id = session["user_id"]
    product = Product.query.get_or_404(product_id)
    cart = Cart.query.filter_by(user_id=user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.session.add(cart)
        db.session.commit()
    cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
    if cart_item:
        cart_item.quantity += 1
    else:
        cart_item = CartItem(cart_id=cart.id, product_id=product_id, quantity=1)
        db.session.add(cart_item)
    db.session.commit()
    flash("Product added to cart.", "success")
    return redirect(url_for("shop"))

@app.route("/cart")
@login_required
def cart():
    user_id = session["user_id"]
    cart = Cart.query.filter_by(user_id=user_id).first()
    cart_items = cart.items if cart else []
    return render_template("cart.html", cart_items=cart_items)

@app.route("/remove_from_cart/<int:item_id>")
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Item removed from cart.", "success")
    return redirect(url_for("cart"))

# ---------------------------
# CHECKOUT & PAYMENT
# ---------------------------
@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user_id = session["user_id"]
    cart = Cart.query.filter_by(user_id=user_id).first()
    cart_items = cart.items if cart else []
    total_price = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == "POST":
        if not cart_items:
            flash("Your cart is empty!", "error")
            return redirect(url_for("shop"))

        # --- Check COD selection ---
        payment_method = request.form.get("payment_method")
        if not payment_method or payment_method != "cod":
            flash("You must select Cash on Delivery (COD) to proceed.", "error")
            return redirect(url_for("checkout"))
        # --------------------------------

        # Check stock
        for item in cart_items:
            if item.quantity > item.product.stock:
                flash(f"Not enough stock for {item.product.name}", "error")
                return redirect(url_for("cart"))

        # Generate order ID
        last_sale = Sale.query.order_by(Sale.order_id.desc()).first()
        new_order_id = last_sale.order_id + 1 if last_sale and last_sale.order_id else 1

        # Save each item as a Sale
        for item in cart_items:
            item.product.stock -= item.quantity
            sale = Sale(
                user_id=user_id,
                product_id=item.product.id,
                quantity=item.quantity,
                total_price=item.product.price * item.quantity,
                order_id=new_order_id,
                sale_date=datetime.utcnow(),
                status="Pending",
                payment_method="COD"
            )
            db.session.add(sale)

        db.session.commit()

        # Clear the cart
        CartItem.query.filter_by(cart_id=cart.id).delete()
        db.session.commit()

        flash("Order placed successfully! You can pay on delivery.", "success")
        return redirect(url_for("order_summary", order_id=new_order_id))

    return render_template("checkout_summary.html", cart_items=cart_items, total_price=total_price)


@app.route("/order_summary/<int:order_id>")
@login_required
def order_summary(order_id):
    user_id = session["user_id"]
    sales = Sale.query.filter_by(user_id=user_id, order_id=order_id).all()
    return render_template("order_summary.html", sales=sales)

@app.route("/checkout_summary", methods=["GET", "POST"])
@login_required
def checkout_summary():
    user_id = session["user_id"]
    cart = Cart.query.filter_by(user_id=user_id).first()
    cart_items = cart.items if cart else []

    if not cart_items:
        flash("Your cart is empty!", "error")
        return redirect(url_for("shop"))

    total_price = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == "POST":
        last_sale = Sale.query.order_by(Sale.order_id.desc()).first()
        new_order_id = last_sale.order_id + 1 if last_sale and last_sale.order_id else 1

        for item in cart_items:
            if item.quantity > item.product.stock:
                flash(f"Not enough stock for {item.product.name}", "error")
                return redirect(url_for("cart"))

            # Reduce stock
            item.product.stock -= item.quantity

            # Create sale with status "Pending"
            sale = Sale(
                user_id=user_id,
                product_id=item.product.id,
                quantity=item.quantity,
                total_price=item.product.price * item.quantity,
                order_id=new_order_id,
                status="Pending"  # <-- NEW: default order status
            )
            db.session.add(sale)

        # Clear cart
        CartItem.query.filter_by(cart_id=cart.id).delete()
        db.session.commit()

        flash("Purchase successful! Your order is now Pending.", "success")
        return redirect(url_for("order_summary", order_id=new_order_id))

    return render_template("checkout_summary.html", cart_items=cart_items, total_price=total_price)


# ---------------------------
# PURCHASE HISTORY / ORDER STATUS
# ---------------------------
@app.route("/purchase_history")
@login_required
def purchase_history():
    user_id = session["user_id"]
    sales = Sale.query.filter_by(user_id=user_id).order_by(Sale.sale_date.desc()).all()
    return render_template("purchase_history.html", sales=sales)

@app.route("/mark_complete/<int:sale_id>")
@admin_required
def mark_complete(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    sale.status = "Completed"
    db.session.commit()
    flash(f"Order {sale.order_id} marked as Completed.", "success")
    return redirect(url_for("admin_dashboard"))

# ---------------------------
# EDIT PROFILE
# ---------------------------
@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        phone = request.form['phone'].strip()
        address = request.form['address'].strip()  # ✅ New line added

        user.username = username
        user.email = email
        user.phone = phone
        user.address = address  # ✅ Save address to database

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('edit_profile.html', user=user)

# ---------------------------
# RUN APP
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)
