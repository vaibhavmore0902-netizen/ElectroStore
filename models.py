from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# ---------------------------
# MODELS
# ---------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20))  # Optional phone field
    address = db.Column(db.String(255), nullable=True)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    products = db.relationship('Product', backref='owner', lazy=True, cascade="all, delete-orphan")
    sales = db.relationship('Sale', backref='user', lazy=True, cascade="all, delete-orphan")
    cart = db.relationship('Cart', backref='user', uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.username}>"


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    image_url = db.Column(db.String(300), nullable=True)
    image_url2 = db.Column(db.String(200), nullable=True)
    description = db.Column(db.String(300), nullable=True)

    # Relationships
    cart_items = db.relationship('CartItem', backref='product', lazy=True)
    sales = db.relationship('Sale', backref='product', lazy=True)

    def __repr__(self):
        return f"<Product {self.name}>"


class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    items = db.relationship('CartItem', backref='cart', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Cart {self.id}>"


class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('cart.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)

    def __repr__(self):
        return f"<CartItem {self.product.name} x{self.quantity}>"


class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    order_id = db.Column(db.Integer, nullable=True)  # Groups items per checkout
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Pending")  # <-- New column

    # Relationships already defined via ForeignKey and backrefs
    # Access in template: sale.user.username and sale.product.name

    def __repr__(self):
        return f"<Sale {self.product.name} to {self.user.username} (Order {self.order_id})>"
