import os
import re
import uuid
import io
import shutil
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from datetime import datetime, date, timedelta
import pdfkit
from sqlalchemy import extract, func
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None

# ============================================================
# App & DB Setup
# ============================================================
load_dotenv()

app = Flask(__name__)
CORS(app)

if os.environ.get("VERCEL"):
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:////tmp/gst_tracker.db"
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gst_tracker.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


# ============================================================
# ORM Models — Existing
# ============================================================

class User(db.Model):
    __tablename__ = "users"
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.String(50), unique=True, nullable=False)
    name          = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password      = db.Column(db.String(200), nullable=False)
    business_name = db.Column(db.String(150))
    business_type = db.Column(db.String(50))
    turnover      = db.Column(db.Float, default=0.0)
    gst_number    = db.Column(db.String(20))
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


class Sale(db.Model):
    __tablename__ = "sales"
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.String(50), nullable=False)
    product     = db.Column(db.String(150), nullable=False)
    hsn_code    = db.Column(db.String(20))
    amount      = db.Column(db.Float, nullable=False)
    gst_rate    = db.Column(db.Float, nullable=False)
    gst_amount  = db.Column(db.Float, nullable=False)
    total       = db.Column(db.Float, nullable=False)
    sale_date   = db.Column(db.Date, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class Invoice(db.Model):
    __tablename__ = "invoices"
    id             = db.Column(db.Integer, primary_key=True)
    invoice_id     = db.Column(db.String(50), unique=True, nullable=False)
    user_id        = db.Column(db.String(50))
    invoice_no     = db.Column(db.String(30))
    buyer_name     = db.Column(db.String(150))
    buyer_email    = db.Column(db.String(120))
    buyer_gst      = db.Column(db.String(20))
    buyer_address  = db.Column(db.String(300))
    seller_name    = db.Column(db.String(150))
    seller_address = db.Column(db.String(300))
    seller_gstin   = db.Column(db.String(20))
    subtotal       = db.Column(db.Float)
    total_gst      = db.Column(db.Float)
    grand_total    = db.Column(db.Float)
    total_amount   = db.Column(db.String(30))
    html_content   = db.Column(db.Text)
    invoice_date   = db.Column(db.Date, default=date.today)
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"
    id             = db.Column(db.Integer, primary_key=True)
    invoice_id     = db.Column(db.Integer, db.ForeignKey("invoices.id"))
    product_name   = db.Column(db.String(150))
    hsn_code       = db.Column(db.String(20))
    quantity       = db.Column(db.Float)
    rate           = db.Column(db.Float)
    taxable_amount = db.Column(db.Float)
    gst_rate       = db.Column(db.Float)
    gst_amount     = db.Column(db.Float)
    total_amount   = db.Column(db.Float)
    invoice        = db.relationship("Invoice", backref="items")


class HsnProduct(db.Model):
    __tablename__ = "hsn_products"
    id           = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(150), nullable=False)
    hsn_code     = db.Column(db.String(20), nullable=False)
    gst_rate     = db.Column(db.Float, nullable=False)
    is_exempt    = db.Column(db.Boolean, default=False)


class Deadline(db.Model):
    __tablename__ = "deadlines"
    id           = db.Column(db.Integer, primary_key=True)
    return_name  = db.Column(db.String(50), nullable=False)
    description  = db.Column(db.String(200))
    due_day      = db.Column(db.Integer)
    frequency    = db.Column(db.String(20))
    applies_to   = db.Column(db.String(100))


class PenaltyLog(db.Model):
    __tablename__ = "penalty_logs"
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.String(50))
    return_type   = db.Column(db.String(50))
    due_date      = db.Column(db.Date)
    filed_date    = db.Column(db.Date)
    days_late     = db.Column(db.Integer)
    late_fee      = db.Column(db.Float)
    interest      = db.Column(db.Float)
    total_penalty = db.Column(db.Float)
    calculated_at = db.Column(db.DateTime, default=datetime.utcnow)


# ============================================================
# ORM Models — New Features
# ============================================================

class Expense(db.Model):
    __tablename__ = "expenses"
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.String(50), nullable=False)
    category     = db.Column(db.String(50), nullable=False)
    description  = db.Column(db.String(200))
    amount       = db.Column(db.Float, nullable=False)
    expense_date = db.Column(db.Date, nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)


class Customer(db.Model):
    __tablename__ = "customers"
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.String(50), nullable=False)
    name       = db.Column(db.String(150), nullable=False)
    phone      = db.Column(db.String(20))
    email      = db.Column(db.String(120))
    address    = db.Column(db.String(300))
    gst_number = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    transactions = db.relationship("CustomerTransaction", backref="customer", lazy=True)


class CustomerTransaction(db.Model):
    __tablename__ = "customer_transactions"
    id          = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    user_id     = db.Column(db.String(50), nullable=False)
    txn_type    = db.Column(db.String(20), nullable=False)   # 'sale' | 'payment_received'
    amount      = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))
    txn_date    = db.Column(db.Date, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class StockItem(db.Model):
    __tablename__ = "stock_items"
    id               = db.Column(db.Integer, primary_key=True)
    user_id          = db.Column(db.String(50), nullable=False)
    product_name     = db.Column(db.String(150), nullable=False)
    hsn_code         = db.Column(db.String(20))
    unit             = db.Column(db.String(20), default="piece")
    current_quantity = db.Column(db.Float, default=0.0)
    minimum_quantity = db.Column(db.Float, default=0.0)
    purchase_price   = db.Column(db.Float, default=0.0)
    selling_price    = db.Column(db.Float, default=0.0)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)
    movements        = db.relationship("StockMovement", backref="stock_item", lazy=True)


class StockMovement(db.Model):
    __tablename__ = "stock_movements"
    id            = db.Column(db.Integer, primary_key=True)
    stock_item_id = db.Column(db.Integer, db.ForeignKey("stock_items.id"), nullable=False)
    user_id       = db.Column(db.String(50), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)  # 'stock_in' | 'stock_out'
    quantity      = db.Column(db.Float, nullable=False)
    note          = db.Column(db.String(200))
    movement_date = db.Column(db.Date, nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)


class CashBook(db.Model):
    __tablename__ = "cashbook"
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.String(50), nullable=False)
    entry_type   = db.Column(db.String(20), nullable=False)  # 'cash_in' | 'cash_out'
    amount       = db.Column(db.Float, nullable=False)
    description  = db.Column(db.String(200))
    payment_mode = db.Column(db.String(20), default="cash")  # cash|upi|card|cheque
    entry_date   = db.Column(db.Date, nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)


class PaymentReminder(db.Model):
    __tablename__ = "payment_reminders"
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.String(50), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=True)
    amount_due  = db.Column(db.Float, nullable=False)
    due_date    = db.Column(db.Date, nullable=False)
    status      = db.Column(db.String(20), default="pending")  # pending|paid|overdue
    note        = db.Column(db.String(300))
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    customer    = db.relationship("Customer", backref="reminders")


# ============================================================
# Helpers
# ============================================================

def _parse_float(value, default=None):
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def _parse_int(value, default=None):
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def _parse_date(value, default=None):
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return default
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return default


# ============================================================
# Seed Data & Demo Seeding
# ============================================================

def seed_demo_customers_for_user(user_id):
    """Populate realistic Indian SME demo customers with details and transactions."""
    if not user_id or Customer.query.filter_by(user_id=user_id).count() > 0:
        return 0
    today_dt = date.today()
    demo_specs = [
        {
            "name": "Suresh Traders",
            "phone": "9876543210",
            "email": "suresh.traders@example.com",
            "address": "Shop 14, APMC Market Yard, Pune, Maharashtra - 411037",
            "gst_number": "27AABCS1429B1Z5",
            "txns": [
                ("sale", 18500.0, "Wholesale grocery & FMCG supply", today_dt - timedelta(days=12)),
                ("sale", 6500.0, "Refill stock invoice #INV-204", today_dt - timedelta(days=4)),
                ("payment_received", 10000.0, "UPI partial settlement", today_dt - timedelta(days=2)),
            ],
            "reminder": (15000.0, today_dt + timedelta(days=3), "Follow up for remaining balance"),
        },
        {
            "name": "Mehta Electronics Pvt Ltd",
            "phone": "9820112233",
            "email": "billing@mehtaelectronics.in",
            "address": "42 Lamington Road, Grant Road East, Mumbai - 400007",
            "gst_number": "27AAACM9876K1Z2",
            "txns": [
                ("sale", 32000.0, "LED displays & accessories lot", today_dt - timedelta(days=18)),
                ("payment_received", 20000.0, "NEFT advance payment", today_dt - timedelta(days=10)),
            ],
            "reminder": (12000.0, today_dt - timedelta(days=2), "Overdue invoice #INV-189"),
        },
        {
            "name": "Ananya Fashion Boutique",
            "phone": "9765432109",
            "email": "ananya.boutique@example.com",
            "address": "78 MG Road, Camp, Bengaluru, Karnataka - 560001",
            "gst_number": "29AADFA4521P1Z8",
            "txns": [
                ("sale", 8400.0, "Cotton garments & packaging", today_dt - timedelta(days=9)),
                ("payment_received", 8400.0, "Full payment via bank transfer", today_dt - timedelta(days=3)),
            ],
            "reminder": None,
        },
        {
            "name": "Kisan Agro & Kirana",
            "phone": "9422019283",
            "email": "kisan.agro@example.com",
            "address": "Plot 9, Station Road, Nashik, Maharashtra - 422001",
            "gst_number": "27ABCFK7712M1Z9",
            "txns": [
                ("sale", 9500.0, "Rice, sugar & spices bulk order", today_dt - timedelta(days=7)),
                ("payment_received", 2000.0, "Cash advance on delivery", today_dt - timedelta(days=6)),
            ],
            "reminder": (7500.0, today_dt + timedelta(days=7), "Monthly credit settlement"),
        },
        {
            "name": "Verma Hardware & Electricals",
            "phone": "9911223344",
            "email": "verma.hardware@example.com",
            "address": "G-12, Sector 18 Market, Noida, Uttar Pradesh - 201301",
            "gst_number": "09AAECV3310R1Z1",
            "txns": [
                ("sale", 14200.0, "Tools, LED bulbs & wiring kits", today_dt - timedelta(days=5)),
                ("payment_received", 5000.0, "Cheque received", today_dt - timedelta(days=1)),
            ],
            "reminder": None,
        },
    ]

    for spec in demo_specs:
        cust = Customer(
            user_id=user_id,
            name=spec["name"],
            phone=spec["phone"],
            email=spec["email"],
            address=spec["address"],
            gst_number=spec["gst_number"],
        )
        db.session.add(cust)
        db.session.flush()
        for ttype, amt, desc, dt in spec["txns"]:
            db.session.add(CustomerTransaction(
                customer_id=cust.id,
                user_id=user_id,
                txn_type=ttype,
                amount=amt,
                description=desc,
                txn_date=dt,
            ))
        if spec["reminder"]:
            r_amt, r_date, r_note = spec["reminder"]
            db.session.add(PaymentReminder(
                user_id=user_id,
                customer_id=cust.id,
                amount_due=r_amt,
                due_date=r_date,
                status="overdue" if r_date < today_dt else "pending",
                note=r_note,
            ))
    db.session.commit()
    return len(demo_specs)


def seed_demo_account():
    """Create a pre-populated demo business account for 1-click exploration."""
    demo_email = "demo@gsttracker.in"
    existing = User.query.filter(func.lower(User.email) == demo_email).first()
    if existing:
        if Customer.query.filter_by(user_id=existing.user_id).count() == 0:
            seed_demo_customers_for_user(existing.user_id)
        return

    demo_uid = "demo-user-001"
    user = User(
        user_id=demo_uid,
        name="Ramesh Kumar",
        email=demo_email,
        password=generate_password_hash("demo1234"),
        business_name="Shree Ganesh Traders",
        business_type="goods",
        turnover=2800000.0,
        gst_number="27AABCR5512H1Z3",
    )
    db.session.add(user)
    db.session.flush()

    today_dt = date.today()
    sample_sales = [
        ("Mobile Phone", "8517", 24000, 18, today_dt),
        ("Cotton Shirt", "6205", 8500, 12, today_dt - timedelta(days=2)),
        ("LED Bulb", "8539", 6000, 12, today_dt - timedelta(days=5)),
        ("Laptop", "8471", 45000, 18, (today_dt.replace(day=1) - timedelta(days=10))),
        ("Furniture", "9403", 28000, 18, (today_dt.replace(day=1) - timedelta(days=40))),
    ]
    for prod, hsn, amt, rate, dt in sample_sales:
        gst_amt = round(amt * rate / 100, 2)
        db.session.add(Sale(
            user_id=demo_uid, product=prod, hsn_code=hsn,
            amount=amt, gst_rate=rate, gst_amount=gst_amt,
            total=amt + gst_amt, sale_date=dt,
        ))

    sample_expenses = [
        ("Shop Rent", "Monthly showroom rent", 12000, today_dt.replace(day=2)),
        ("Electricity Bill", "Shop power bill", 2400, today_dt),
        ("Stock Purchase", "Wholesale replenishment", 18000, (today_dt.replace(day=1) - timedelta(days=12))),
    ]
    for cat, desc, amt, dt in sample_expenses:
        db.session.add(Expense(user_id=demo_uid, category=cat, description=desc, amount=amt, expense_date=dt))

    sample_stock = [
        ("Basmati Rice (25kg)", "1006", "bag", 35, 10, 1450, 1800),
        ("LED Bulb 9W", "8539", "piece", 6, 15, 65, 110),
        ("Cotton Shirt (M)", "6205", "piece", 0, 10, 380, 699),
        ("USB-C Fast Charger", "8504", "piece", 22, 8, 290, 599),
    ]
    for pname, hsn, unit, cur_q, min_q, bp, sp in sample_stock:
        db.session.add(StockItem(
            user_id=demo_uid, product_name=pname, hsn_code=hsn, unit=unit,
            current_quantity=cur_q, minimum_quantity=min_q,
            purchase_price=bp, selling_price=sp,
        ))

    db.session.add_all([
        CashBook(user_id=demo_uid, entry_type="cash_in", amount=8500, description="Counter sales", payment_mode="upi", entry_date=today_dt),
        CashBook(user_id=demo_uid, entry_type="cash_in", amount=4200, description="Walk-in cash sales", payment_mode="cash", entry_date=today_dt),
        CashBook(user_id=demo_uid, entry_type="cash_out", amount=1500, description="Transport & tea", payment_mode="cash", entry_date=today_dt),
    ])
    db.session.commit()
    seed_demo_customers_for_user(demo_uid)


def seed_data():
    try:
        if Deadline.query.count() == 0:
            db.session.add_all([
                Deadline(return_name="GSTR-1",  description="Outward supplies return",
                         due_day=11, frequency="Monthly",  applies_to="Regular taxpayers"),
                Deadline(return_name="GSTR-3B", description="Summary return and tax payment",
                         due_day=20, frequency="Monthly",  applies_to="Regular taxpayers"),
                Deadline(return_name="GSTR-9",  description="Annual return",
                         due_day=31, frequency="Annually (Dec)", applies_to="All taxpayers"),
                Deadline(return_name="CMP-08",  description="Composition dealer payment",
                         due_day=18, frequency="Quarterly", applies_to="Composition dealers"),
            ])
            db.session.commit()

        if HsnProduct.query.count() == 0:
            products = [
                ("Rice", "1006", 0, True), ("Wheat", "1001", 0, True),
                ("Sugar", "1701", 5, False), ("Milk", "0401", 0, True),
                ("Butter", "0405", 12, False), ("Cotton Shirt", "6205", 12, False),
                ("Mobile Phone", "8517", 18, False), ("Laptop", "8471", 18, False),
                ("Biscuits", "1905", 18, False), ("Toothpaste", "3306", 18, False),
                ("Soap", "3401", 18, False), ("Shampoo", "3305", 18, False),
                ("Cement", "2523", 28, False), ("Paint", "3208", 28, False),
                ("Tea", "0902", 5, False), ("Coffee", "0901", 5, False),
                ("Medicines", "3004", 12, False), ("Pen", "9608", 18, False),
                ("Notebook", "4820", 12, False), ("Shoes", "6403", 18, False),
                ("Books", "4901", 0, True), ("Furniture", "9403", 18, False),
                ("Refrigerator", "8418", 18, False), ("Air Conditioner", "8415", 28, False),
                ("Spectacles", "9004", 12, False), ("Spices", "0910", 5, False),
                ("Motorcycle", "8711", 28, False), ("LED Bulb", "8539", 12, False),
                ("Hardware/Tools", "8205", 18, False), ("Restaurant Bill", "9963", 5, False),
            ]
            db.session.add_all([
                HsnProduct(product_name=p, hsn_code=h, gst_rate=r, is_exempt=e)
                for p, h, r, e in products
            ])
            db.session.commit()

        seed_demo_account()
    except Exception:
        db.session.rollback()


# ============================================================
# UI Page Routes
# ============================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')

@app.route('/sales')
def sales_page():
    return render_template('sales.html')

@app.route('/checker')
def checker_page():
    return render_template('checker.html')

@app.route('/invoice')
def invoice_page():
    return render_template('invoice.html')

@app.route('/summary')
def summary_page_route():
    return render_template('summary.html')

# New feature pages
@app.route('/expenses')
def expenses_page():
    return render_template('expenses.html')

@app.route('/customers')
def customers_page():
    return render_template('customers.html')

@app.route('/inventory')
def inventory_page():
    return render_template('inventory.html')

@app.route('/profit-loss')
def profit_loss_page():
    return render_template('profit_loss.html')

@app.route('/cashbook')
def cashbook_page():
    return render_template('cashbook.html')

@app.route('/reminders')
def reminders_page():
    return render_template('reminders.html')


# ============================================================
# REST API — Auth
# ============================================================

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json or {}
    required_fields = ['name', 'email', 'password', 'business_name', 'business_type', 'turnover']
    if not all(k in data and str(data[k]).strip() != '' for k in required_fields):
        return jsonify({"success": False, "message": "All fields are required"}), 400

    email = str(data['email']).strip().lower()
    if not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', email):
        return jsonify({"success": False, "message": "Please enter a valid email address"}), 400

    turnover = _parse_float(data['turnover'])
    if turnover is None or turnover < 0:
        return jsonify({"success": False, "message": "Turnover must be a valid non-negative number"}), 400

    if User.query.filter(func.lower(User.email) == email).first():
        return jsonify({"success": False, "message": "Email already registered"}), 400

    new_uid = str(uuid.uuid4())
    user = User(
        user_id=new_uid,
        name=str(data['name']).strip(),
        email=email,
        password=generate_password_hash(str(data['password'])),
        business_name=str(data['business_name']).strip(),
        business_type=str(data['business_type']).strip().lower(),
        turnover=turnover,
        gst_number=str(data.get('gst_number', '')).strip().upper() or None,
    )
    try:
        db.session.add(user)
        db.session.commit()
        seed_demo_customers_for_user(new_uid)
        return jsonify({"success": True, "message": "Registered successfully. Please login.",
                        "user_id": new_uid}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/login', methods=['POST'])
def login():
    data = request.json or {}
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required"}), 400

    user = User.query.filter(func.lower(User.email) == email).first()
    if user:
        valid = False
        if user.password.startswith(('scrypt:', 'pbkdf2:')):
            valid = check_password_hash(user.password, password)
        else:
            valid = (user.password == password)
            if valid:
                user.password = generate_password_hash(password)
                db.session.commit()
        if valid:
            return jsonify({"success": True, "user_id": user.user_id,
                            "name": user.name, "business_name": user.business_name or ''}), 200
    return jsonify({"success": False, "message": "Invalid email or password"}), 401


# ============================================================
# REST API — Enhanced Dashboard
# ============================================================

@app.route('/api/dashboard/<user_id>', methods=['GET'])
def get_dashboard_data(user_id):
    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    today_date = date.today()

    # GST Deadline (GSTR-3B → 20th)
    deadline_day = 20
    next_deadline = today_date.replace(day=deadline_day)
    if today_date.day > deadline_day:
        if today_date.month == 12:
            next_deadline = next_deadline.replace(year=today_date.year + 1, month=1)
        else:
            next_deadline = next_deadline.replace(month=today_date.month + 1)
    days_remaining = (next_deadline - today_date).days

    # This month sales
    sales_this_month = Sale.query.filter(
        Sale.user_id == user_id,
        extract('month', Sale.sale_date) == today_date.month,
        extract('year', Sale.sale_date) == today_date.year
    ).all()
    total_sales = sum(s.amount for s in sales_this_month)
    total_gst   = sum(s.gst_amount for s in sales_this_month)

    # This month expenses
    expenses_this_month = Expense.query.filter(
        Expense.user_id == user_id,
        extract('month', Expense.expense_date) == today_date.month,
        extract('year', Expense.expense_date) == today_date.year
    ).all()
    total_expenses = sum(e.amount for e in expenses_this_month)

    # Net profit
    net_profit = total_sales - total_expenses - total_gst

    # Today's cashbook closing balance
    cash_in_today  = db.session.query(func.sum(CashBook.amount)).filter(
        CashBook.user_id == user_id,
        CashBook.entry_type == 'cash_in',
        CashBook.entry_date == today_date
    ).scalar() or 0
    cash_out_today = db.session.query(func.sum(CashBook.amount)).filter(
        CashBook.user_id == user_id,
        CashBook.entry_type == 'cash_out',
        CashBook.entry_date == today_date
    ).scalar() or 0
    closing_balance = cash_in_today - cash_out_today

    # Outstanding udhari (sum of all sale txns - payment_received txns across customers)
    customers = Customer.query.filter_by(user_id=user_id).all()
    total_outstanding = 0
    top_debtors = []
    for c in customers:
        sales_amt    = sum(t.amount for t in c.transactions if t.txn_type == 'sale')
        payments_amt = sum(t.amount for t in c.transactions if t.txn_type == 'payment_received')
        balance = sales_amt - payments_amt
        if balance > 0:
            total_outstanding += balance
            top_debtors.append({"name": c.name, "phone": c.phone or '', "balance": balance})
    top_debtors.sort(key=lambda x: x['balance'], reverse=True)
    top_debtors = top_debtors[:3]

    # Stock alerts
    stock_items = StockItem.query.filter_by(user_id=user_id).all()
    low_stock_count     = sum(1 for s in stock_items if 0 < s.current_quantity <= s.minimum_quantity)
    out_of_stock_count  = sum(1 for s in stock_items if s.current_quantity <= 0)
    low_stock_items = [
        {"name": s.product_name, "qty": s.current_quantity, "unit": s.unit, "min": s.minimum_quantity}
        for s in stock_items if s.current_quantity <= s.minimum_quantity
    ]

    # Payment reminders — auto-update overdue
    all_reminders = PaymentReminder.query.filter(
        PaymentReminder.user_id == user_id,
        PaymentReminder.status != 'paid'
    ).all()
    for r in all_reminders:
        if r.due_date < today_date and r.status == 'pending':
            r.status = 'overdue'
    db.session.commit()

    overdue_count   = sum(1 for r in all_reminders if r.status == 'overdue')
    due_today_count = sum(1 for r in all_reminders if r.due_date == today_date and r.status == 'pending')

    # Recent 5 sales
    recent_sales = Sale.query.filter_by(user_id=user_id).order_by(Sale.sale_date.desc(), Sale.id.desc()).limit(5).all()
    recent_list = [{"product": s.product, "amount": s.amount,
                    "gst_amount": s.gst_amount, "gst_rate": s.gst_rate,
                    "date": s.sale_date.isoformat()} for s in recent_sales]

    return jsonify({
        "success": True,
        "name": user.name,
        "business_name": user.business_name or '',
        "total_sales_month":    total_sales,
        "gst_collected":        total_gst,
        "gst_payable":          total_gst,
        "total_expenses_month": total_expenses,
        "net_profit_month":     net_profit,
        "today_closing_balance": closing_balance,
        "total_outstanding":    total_outstanding,
        "low_stock_count":      low_stock_count,
        "out_of_stock_count":   out_of_stock_count,
        "overdue_reminders_count": overdue_count,
        "due_today_count":      due_today_count,
        "next_deadline_days":   days_remaining,
        "next_deadline_date":   next_deadline.strftime("%d %b %Y"),
        "recent_sales":         recent_list,
        "top_debtors":          top_debtors,
        "low_stock_items":      low_stock_items,
    }), 200


# ============================================================
# REST API — Sales
# ============================================================

@app.route('/api/add-sale', methods=['POST'])
def add_sale():
    data = request.json or {}
    required_fields = ['user_id', 'date', 'product', 'amount', 'gst_rate']
    if not all(k in data and str(data[k]).strip() != '' for k in required_fields):
        return jsonify({"success": False, "message": "Missing required fields"}), 400

    amount = _parse_float(data['amount'])
    gst_rate = _parse_float(data['gst_rate'])
    if amount is None or amount <= 0:
        return jsonify({"success": False, "message": "Amount must be a positive number"}), 400
    if gst_rate is None or gst_rate < 0:
        return jsonify({"success": False, "message": "GST rate must be a non-negative number"}), 400

    sale_date = _parse_date(data['date'])
    if not sale_date:
        return jsonify({"success": False, "message": "Invalid date format. Use YYYY-MM-DD"}), 400

    gst_amount = round((amount * gst_rate) / 100, 2)
    total      = round(amount + gst_amount, 2)

    sale = Sale(user_id=str(data['user_id']).strip(), product=str(data['product']).strip(),
                hsn_code=str(data.get('hsn_code', '')).strip(), amount=amount,
                gst_rate=gst_rate, gst_amount=gst_amount, total=total, sale_date=sale_date)
    try:
        db.session.add(sale)
        db.session.commit()
        return jsonify({"success": True,
                        "id": sale.id,
                        "message": f"Sale added! GST collected: \u20b9{gst_amount:.2f}",
                        "gst_collected": gst_amount}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/sales', methods=['GET'])
def get_sales():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "User ID required"}), 400
    sales = Sale.query.filter_by(user_id=user_id).order_by(Sale.sale_date.desc(), Sale.id.desc()).all()
    return jsonify({"success": True, "sales": [
        {"id": s.id, "product": s.product, "hsn_code": s.hsn_code or '',
         "amount": s.amount, "gst_rate": s.gst_rate, "gst_amount": s.gst_amount,
         "total": s.total, "date": s.sale_date.isoformat()} for s in sales
    ]}), 200


@app.route('/api/sales/<int:sid>', methods=['DELETE'])
def delete_sale(sid):
    sale = db.session.get(Sale, sid)
    if not sale:
        return jsonify({"success": False, "message": "Sale not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and sale.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        db.session.delete(sale)
        db.session.commit()
        return jsonify({"success": True, "message": "Sale deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# REST API — Summary / Chart
# ============================================================

@app.route('/api/summary', methods=['GET'])
def get_summary():
    user_id = request.args.get('user_id')
    month   = (request.args.get('month') or '').strip()
    if not user_id:
        return jsonify({"success": False, "message": "User ID required"}), 400
    base_q = Sale.query.filter_by(user_id=user_id)
    if month:
        try:
            y, m = month.split('-')
            base_q = base_q.filter(
                extract('year',  Sale.sale_date) == int(y),
                extract('month', Sale.sale_date) == int(m)
            )
        except ValueError:
            return jsonify({"success": False, "message": "Invalid month format"}), 400
    sales = base_q.all()
    today = datetime.now()
    chart_data = []
    for i in range(5, -1, -1):
        cm = today.month - i
        cy = today.year
        if cm <= 0: cm += 12; cy -= 1
        m_sales = Sale.query.filter(Sale.user_id == user_id,
            extract('year', Sale.sale_date) == cy,
            extract('month', Sale.sale_date) == cm).all()
        chart_data.append({"month": datetime(cy, cm, 1).strftime('%b %Y'),
                            "sales": sum(s.amount for s in m_sales),
                            "gst":   sum(s.gst_amount for s in m_sales)})
    return jsonify({"success": True,
        "total_sales": sum(s.amount for s in sales),
        "total_gst_collected": sum(s.gst_amount for s in sales),
        "net_gst_payable": sum(s.gst_amount for s in sales),
        "sales_count": len(sales), "chart_data": chart_data}), 200


# ============================================================
# REST API — Eligibility & HSN Search
# ============================================================

@app.route('/api/check-eligibility', methods=['GET'])
def check_eligibility():
    turnover = _parse_float(request.args.get('turnover', '0'))
    if turnover is None or turnover < 0:
        return jsonify({"success": False, "message": "Turnover must be a valid non-negative number"}), 400
    business_type = request.args.get('business_type', 'goods').strip().lower()
    if business_type not in ('goods', 'services'):
        business_type = 'goods'
    threshold            = 4000000 if business_type == 'goods' else 2000000
    needs_registration   = turnover > threshold
    composition_eligible = turnover <= 15000000
    return jsonify({"success": True, "turnover": turnover, "threshold": threshold,
        "needs_registration": needs_registration,
        "composition_eligible": composition_eligible,
        "message": "Registration Required" if needs_registration else "Registration Not Required",
        "docs_needed": ["PAN Card of the Business or Applicant", "Aadhar Card",
            "Proof of Business Registration",
            "Identity and Address Proof of Promoters/Director",
            "Bank Account Statement/Canceled Cheque"]}), 200


@app.route('/api/hsn-search', methods=['GET'])
def hsn_search():
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return jsonify({"success": True, "results": []}), 200
    results = HsnProduct.query.filter(HsnProduct.product_name.ilike(f"%{query}%")).all()
    return jsonify({"success": True, "results": [
        {"product_name": p.product_name, "hsn_code": p.hsn_code,
         "gst_rate": p.gst_rate, "is_exempt": p.is_exempt} for p in results
    ]}), 200


# ============================================================
# REST API — Penalty (kept as API, no separate page)
# ============================================================

@app.route('/api/penalty', methods=['POST'])
def calculate_penalty():
    data      = request.json or {}
    days_late = _parse_int(data.get('days_late', 0), default=None)
    tax_due   = _parse_float(data.get('tax_due', 0), default=None)
    if days_late is None or days_late < 0:
        return jsonify({"success": False, "message": "days_late must be a non-negative integer"}), 400
    if tax_due is None or tax_due < 0:
        return jsonify({"success": False, "message": "tax_due must be a non-negative number"}), 400
    daily_penalty = days_late * 50
    interest      = (tax_due * 0.18 * days_late) / 365
    total_penalty = daily_penalty + interest
    user_id = data.get('user_id')
    if user_id and days_late > 0:
        try:
            db.session.add(PenaltyLog(user_id=user_id,
                return_type=data.get('return_type', 'Unknown'),
                days_late=days_late, late_fee=round(daily_penalty, 2),
                interest=round(interest, 2), total_penalty=round(total_penalty, 2)))
            db.session.commit()
        except Exception:
            db.session.rollback()
    return jsonify({"success": True, "days_late": days_late,
        "daily_penalty_component": daily_penalty,
        "interest_component": round(interest, 2),
        "total_penalty": round(total_penalty, 2)}), 200


# ============================================================
# REST API — Invoice
# ============================================================

@app.route('/api/generate-invoice', methods=['POST'])
def generate_invoice():
    return jsonify({"success": True, "message": "Invoice generated successfully",
                    "invoice_data": request.json or {}}), 200


@app.route('/api/invoice/save', methods=['POST'])
def save_invoice():
    data = request.json or {}
    new_invoice_id = str(uuid.uuid4())
    inv_date = _parse_date(data.get('invoice_date'), default=date.today())
    subtotal = _parse_float(data.get('subtotal'), default=0.0)
    total_gst = _parse_float(data.get('total_gst'), default=0.0)
    grand_total = _parse_float(data.get('grand_total'), default=0.0)

    invoice = Invoice(
        invoice_id=new_invoice_id,
        user_id=data.get('user_id', 'guest'),
        invoice_no=data.get('invoice_no', ''),
        buyer_name=data.get('buyer_name', ''),
        buyer_email=data.get('buyer_email', ''),
        buyer_gst=data.get('buyer_gstin', ''),
        buyer_address=data.get('buyer_address', ''),
        seller_name=data.get('seller_name', ''),
        seller_address=data.get('seller_address', ''),
        seller_gstin=data.get('seller_gstin', ''),
        subtotal=subtotal,
        total_gst=total_gst,
        grand_total=grand_total,
        total_amount=str(data.get('total_amount', grand_total or '0')),
        html_content=data.get('html_content', ''),
        invoice_date=inv_date,
    )
    try:
        db.session.add(invoice)
        db.session.flush()
        for it in data.get('items', []):
            qty = _parse_float(it.get('qty'), default=1.0)
            rate = _parse_float(it.get('rate'), default=0.0)
            taxable = _parse_float(it.get('taxableAmount'), default=qty * rate)
            gst_rate = _parse_float(it.get('gstRate'), default=0.0)
            gst_amt = _parse_float(it.get('gstAmount'), default=(taxable * gst_rate) / 100)
            tot_amt = _parse_float(it.get('totalAmount'), default=taxable + gst_amt)
            db.session.add(InvoiceItem(
                invoice_id=invoice.id,
                product_name=it.get('name', ''),
                hsn_code=it.get('hsn', ''),
                quantity=qty,
                rate=rate,
                taxable_amount=taxable,
                gst_rate=gst_rate,
                gst_amount=gst_amt,
                total_amount=tot_amt,
            ))
        db.session.commit()
        return jsonify({"success": True, "invoice_id": new_invoice_id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


def _clean_pdf_text(text):
    if text is None:
        return ""
    cleaned = str(text).replace("\u20b9", "Rs.").replace("\u2014", "-").replace("\u2013", "-")
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def _number_to_words_inr(num):
    num = int(round(num))
    if num <= 0:
        return "Zero"
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
            "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
            "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def two_digits(n):
        if n < 20:
            return ones[n]
        return (tens[n // 10] + (" " + ones[n % 10] if n % 10 else "")).strip()

    parts = []
    if num >= 10000000:
        parts.append(_number_to_words_inr(num // 10000000) + " Crore")
        num %= 10000000
    if num >= 100000:
        parts.append(two_digits(num // 100000) + " Lakh")
        num %= 100000
    if num >= 1000:
        parts.append(two_digits(num // 1000) + " Thousand")
        num %= 1000
    if num >= 100:
        parts.append(ones[num // 100] + " Hundred")
        num %= 100
    if num > 0:
        if parts:
            parts.append("and " + two_digits(num))
        else:
            parts.append(two_digits(num))
    return " ".join(parts).strip()


def _generate_fpdf_invoice(invoice_obj):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(115, 9, _clean_pdf_text(invoice_obj.seller_name or "Your Business"))
    pdf.set_text_color(17, 24, 39)
    pdf.cell(0, 9, "TAX INVOICE", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(75, 85, 99)
    seller_addr = _clean_pdf_text(invoice_obj.seller_address or "Seller Address").replace("\n", ", ")
    inv_no = _clean_pdf_text(invoice_obj.invoice_no or invoice_obj.invoice_id)
    inv_dt = invoice_obj.invoice_date.strftime("%d-%m-%Y") if invoice_obj.invoice_date else date.today().strftime("%d-%m-%Y")
    pdf.cell(115, 5, seller_addr[:65])
    pdf.cell(0, 5, f"Invoice No: #{inv_no}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(115, 5, f"GSTIN: {_clean_pdf_text(invoice_obj.seller_gstin or 'Not Provided')}")
    pdf.cell(0, 5, f"Date: {inv_dt}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_draw_color(79, 70, 229)
    pdf.set_line_width(0.6)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(5)

    # Buyer info
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(107, 114, 128)
    pdf.cell(0, 5, "BILLED TO", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(17, 24, 39)
    pdf.cell(0, 6, _clean_pdf_text(invoice_obj.buyer_name or "Buyer Name"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(75, 85, 99)
    if invoice_obj.buyer_address:
        pdf.multi_cell(0, 5, _clean_pdf_text(invoice_obj.buyer_address))
    pdf.cell(0, 5, f"GSTIN: {_clean_pdf_text(invoice_obj.buyer_gst or 'Not Provided')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Items Table
    widths = [8, 54, 18, 14, 22, 24, 14, 22, 24]
    headers = ["#", "Product/Service", "HSN", "Qty", "Rate", "Taxable", "GST%", "GST Amt", "Total"]
    pdf.set_fill_color(243, 244, 246)
    pdf.set_draw_color(209, 213, 219)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(55, 65, 81)
    for w, h in zip(widths, headers):
        align = "R" if h in ("Rate", "Taxable", "GST%", "GST Amt", "Total") else ("C" if h in ("#", "HSN", "Qty") else "L")
        pdf.cell(w, 7, h, border=1, align=align, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(17, 24, 39)
    items = invoice_obj.items or []
    subtotal = 0.0
    total_gst = 0.0
    for idx, it in enumerate(items, 1):
        taxable = float(it.taxable_amount or 0)
        gst_amt = float(it.gst_amount or 0)
        tot_amt = float(it.total_amount or (taxable + gst_amt))
        subtotal += taxable
        total_gst += gst_amt
        row = [
            str(idx),
            _clean_pdf_text((it.product_name or "")[:28]),
            _clean_pdf_text(it.hsn_code or "-"),
            f"{it.quantity or 0:g}",
            f"{it.rate or 0:.2f}",
            f"{taxable:.2f}",
            f"{it.gst_rate or 0:g}%",
            f"{gst_amt:.2f}",
            f"{tot_amt:.2f}",
        ]
        for w, val, h in zip(widths, row, headers):
            align = "R" if h in ("Rate", "Taxable", "GST%", "GST Amt", "Total") else ("C" if h in ("#", "HSN", "Qty") else "L")
            pdf.cell(w, 7, val, border=1, align=align)
        pdf.ln()

    if not items:
        pdf.cell(sum(widths), 8, "No line items recorded.", border=1, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    grand_total = (subtotal + total_gst) if items else float(invoice_obj.grand_total or 0)
    disp_subtotal = subtotal if items else float(invoice_obj.subtotal or 0)
    disp_gst = total_gst if items else float(invoice_obj.total_gst or 0)

    # Amount in words + Totals side-by-side
    y_start = pdf.get_y()
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(107, 114, 128)
    pdf.cell(110, 5, "AMOUNT IN WORDS", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(17, 24, 39)
    pdf.multi_cell(110, 5, f"Rupees {_number_to_words_inr(grand_total)} Only")

    pdf.set_xy(130, y_start)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(40, 6, "Total Taxable:", align="L")
    pdf.cell(30, 6, f"Rs.{disp_subtotal:,.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(130)
    pdf.cell(40, 6, "Total GST:", align="L")
    pdf.cell(30, 6, f"Rs.{disp_gst:,.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(130)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(40, 8, "Grand Total:", align="L")
    total_str = _clean_pdf_text(invoice_obj.total_amount) if not items and invoice_obj.total_amount else f"Rs.{grand_total:,.2f}"
    pdf.cell(30, 8, total_str, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(16)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(107, 114, 128)
    pdf.cell(0, 5, f"For {_clean_pdf_text(invoice_obj.seller_name or 'Your Business')}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_text_color(17, 24, 39)
    pdf.cell(0, 5, "Authorized Signatory", align="R", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())


def generate_invoice_pdf(invoice_obj):
    if FPDF is not None:
        return _generate_fpdf_invoice(invoice_obj)

    html_content = invoice_obj.html_content or '<h1>Invoice</h1>'
    path_wk = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    wk_bin = path_wk if os.path.exists(path_wk) else shutil.which("wkhtmltopdf")
    opts = {'enable-local-file-access': None, 'encoding': 'UTF-8', 'quiet': ''}
    if wk_bin:
        config = pdfkit.configuration(wkhtmltopdf=wk_bin)
        return pdfkit.from_string(html_content, False, options=opts, configuration=config)

    raise RuntimeError("No PDF generator backend available (install fpdf2 or wkhtmltopdf)")


@app.route('/api/invoice/email-status', methods=['GET'])
def invoice_email_status():
    from email_helper import get_email_config_status
    return jsonify({"success": True, **get_email_config_status()}), 200


@app.route('/invoice/download/<invoice_id>', methods=['GET'])
def download_invoice(invoice_id):
    invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()
    if not invoice:
        return "Invoice not found", 404
    try:
        pdf = generate_invoice_pdf(invoice)
        fname = f"Invoice_{invoice.invoice_no or invoice_id}_{invoice.buyer_name or 'Buyer'}.pdf"
        return send_file(io.BytesIO(pdf), download_name=fname.replace(" ", "_"),
                         as_attachment=True, mimetype='application/pdf')
    except Exception as e:
        return f"Error generating PDF: {str(e)}", 500


@app.route('/api/invoice/send-email', methods=['POST'])
def send_invoice_email_route():
    from email_helper import send_invoice_email
    data           = request.json or {}
    receiver_email = data.get('receiver_email', '').strip()
    invoice_id     = data.get('invoice_id', '').strip()
    custom_message = data.get('message', '').strip()
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    if not receiver_email:
        return jsonify({"success": False, "message": "Please enter receiver email"}), 400
    if not re.match(pattern, receiver_email):
        return jsonify({"success": False, "message": "Please enter a valid email address"}), 400
    if not invoice_id:
        return jsonify({"success": False, "message": "invoice_id is required"}), 400
    invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()
    if not invoice:
        return jsonify({"success": False, "message": "Invoice not found."}), 404
    result = send_invoice_email(receiver_email=receiver_email,
        buyer_name=invoice.buyer_name or 'Buyer', seller_name=invoice.seller_name or 'Seller',
        invoice_number=invoice.invoice_no or invoice_id,
        total_amount=invoice.total_amount or '0',
        pdf_bytes=generate_invoice_pdf(invoice),
        custom_message=custom_message)
    status_code = 200 if result['success'] else (400 if result.get('configured') is False else 500)
    return jsonify(result), status_code


# ============================================================
# REST API — Expenses
# ============================================================

@app.route('/api/expenses', methods=['GET'])
def get_expenses():
    user_id  = request.args.get('user_id')
    month    = request.args.get('month')
    category = request.args.get('category', '')
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    q = Expense.query.filter_by(user_id=user_id)
    if month:
        try:
            y, m = month.split('-')
            q = q.filter(extract('year', Expense.expense_date) == int(y),
                         extract('month', Expense.expense_date) == int(m))
        except ValueError:
            pass
    if category:
        q = q.filter_by(category=category)
    expenses = q.order_by(Expense.expense_date.desc(), Expense.id.desc()).all()
    total = sum(e.amount for e in expenses)
    return jsonify({"success": True, "total": total, "expenses": [
        {"id": e.id, "category": e.category, "description": e.description,
         "amount": e.amount, "date": e.expense_date.isoformat()} for e in expenses
    ]}), 200


@app.route('/api/expenses/add', methods=['POST'])
def add_expense():
    data = request.json or {}
    required = ['user_id', 'category', 'amount', 'date']
    if not all(k in data and str(data[k]).strip() != '' for k in required):
        return jsonify({"success": False, "message": "Missing required fields"}), 400
    amount = _parse_float(data['amount'])
    if amount is None or amount <= 0:
        return jsonify({"success": False, "message": "Amount must be a positive number"}), 400
    exp_date = _parse_date(data['date'])
    if not exp_date:
        return jsonify({"success": False, "message": "Invalid date format"}), 400
    try:
        exp = Expense(user_id=str(data['user_id']).strip(), category=str(data['category']).strip(),
                      description=str(data.get('description', '')).strip(),
                      amount=amount,
                      expense_date=exp_date)
        db.session.add(exp)
        db.session.commit()
        return jsonify({"success": True, "id": exp.id, "message": "Expense added successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/expenses/<int:eid>', methods=['DELETE'])
def delete_expense(eid):
    exp = db.session.get(Expense, eid)
    if not exp:
        return jsonify({"success": False, "message": "Expense not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and exp.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        db.session.delete(exp)
        db.session.commit()
        return jsonify({"success": True, "message": "Expense deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# REST API — Customers
# ============================================================

@app.route('/api/customers', methods=['GET'])
def get_customers():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    customers = Customer.query.filter_by(user_id=user_id).order_by(Customer.name).all()
    result = []
    for c in customers:
        sales_amt    = sum(t.amount for t in c.transactions if t.txn_type == 'sale')
        payments_amt = sum(t.amount for t in c.transactions if t.txn_type == 'payment_received')
        balance = sales_amt - payments_amt
        result.append({"id": c.id, "name": c.name, "phone": c.phone or '',
                        "email": c.email or '', "address": c.address or '',
                        "gst_number": c.gst_number or '', "balance": round(balance, 2)})
    total_outstanding = sum(r['balance'] for r in result if r['balance'] > 0)
    return jsonify({"success": True, "customers": result,
                    "total_outstanding": round(total_outstanding, 2)}), 200


@app.route('/api/customers/seed-demo', methods=['POST'])
def seed_demo_customers_route():
    data = request.json or {}
    user_id = str(data.get('user_id', '')).strip()
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    added = seed_demo_customers_for_user(user_id)
    if added == 0:
        return jsonify({"success": True, "added": 0, "message": "Customers already exist for this account."}), 200
    return jsonify({"success": True, "added": added, "message": f"Added {added} demo customers with sample transactions!"}), 201


@app.route('/api/customers/add', methods=['POST'])
def add_customer():
    data = request.json or {}
    if not str(data.get('user_id', '')).strip() or not str(data.get('name', '')).strip():
        return jsonify({"success": False, "message": "user_id and name required"}), 400
    try:
        c = Customer(user_id=str(data['user_id']).strip(), name=str(data['name']).strip(),
                     phone=str(data.get('phone', '')).strip(),
                     email=str(data.get('email', '')).strip(),
                     address=str(data.get('address', '')).strip(),
                     gst_number=str(data.get('gst_number', '')).strip().upper())
        db.session.add(c)
        db.session.commit()
        return jsonify({"success": True, "message": "Customer added", "id": c.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/customers/<int:cid>', methods=['GET'])
def get_customer_detail(cid):
    c = db.session.get(Customer, cid)
    if not c:
        return jsonify({"success": False, "message": "Customer not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and c.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    txns = CustomerTransaction.query.filter_by(customer_id=cid).order_by(
        CustomerTransaction.txn_date.desc(), CustomerTransaction.id.desc()).all()
    sales_total    = sum(t.amount for t in txns if t.txn_type == 'sale')
    payments_total = sum(t.amount for t in txns if t.txn_type == 'payment_received')
    balance = sales_total - payments_total
    return jsonify({"success": True,
        "customer": {"id": c.id, "name": c.name, "phone": c.phone or '',
                     "email": c.email or '', "address": c.address or '',
                     "gst_number": c.gst_number or '', "balance": round(balance, 2)},
        "transactions": [{"id": t.id, "type": t.txn_type, "amount": t.amount,
                           "description": t.description or '', "date": t.txn_date.isoformat()}
                          for t in txns]}), 200


@app.route('/api/customers/<int:cid>', methods=['DELETE'])
def delete_customer(cid):
    c = db.session.get(Customer, cid)
    if not c:
        return jsonify({"success": False, "message": "Customer not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and c.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        CustomerTransaction.query.filter_by(customer_id=cid).delete()
        PaymentReminder.query.filter_by(customer_id=cid).update({"customer_id": None})
        db.session.delete(c)
        db.session.commit()
        return jsonify({"success": True, "message": "Customer deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/customers/transaction', methods=['POST'])
def add_customer_transaction():
    data = request.json or {}
    required = ['user_id', 'customer_id', 'type', 'amount', 'date']
    if not all(k in data and str(data[k]).strip() != '' for k in required):
        return jsonify({"success": False, "message": "Missing fields"}), 400
    if data['type'] not in ('sale', 'payment_received'):
        return jsonify({"success": False, "message": "type must be 'sale' or 'payment_received'"}), 400
    cid = _parse_int(data['customer_id'])
    amount = _parse_float(data['amount'])
    txn_date = _parse_date(data['date'])
    if cid is None:
        return jsonify({"success": False, "message": "Invalid customer_id"}), 400
    if amount is None or amount <= 0:
        return jsonify({"success": False, "message": "Amount must be a positive number"}), 400
    if not txn_date:
        return jsonify({"success": False, "message": "Invalid date format"}), 400
    customer = db.session.get(Customer, cid)
    if not customer:
        return jsonify({"success": False, "message": "Customer not found"}), 404
    try:
        txn = CustomerTransaction(
            customer_id=cid, user_id=str(data['user_id']).strip(),
            txn_type=data['type'], amount=amount,
            description=str(data.get('description', '')).strip(),
            txn_date=txn_date)
        db.session.add(txn)
        db.session.commit()
        return jsonify({"success": True, "message": "Transaction recorded"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# REST API — Inventory
# ============================================================

@app.route('/api/inventory', methods=['GET'])
def get_inventory():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    items = StockItem.query.filter_by(user_id=user_id).order_by(StockItem.product_name).all()
    return jsonify({"success": True, "items": [
        {"id": i.id, "product_name": i.product_name, "hsn_code": i.hsn_code or '',
         "unit": i.unit, "current_quantity": i.current_quantity,
         "minimum_quantity": i.minimum_quantity, "purchase_price": i.purchase_price,
         "selling_price": i.selling_price} for i in items
    ]}), 200


@app.route('/api/inventory/add', methods=['POST'])
def add_stock_item():
    data = request.json or {}
    if not str(data.get('user_id', '')).strip() or not str(data.get('product_name', '')).strip():
        return jsonify({"success": False, "message": "user_id and product_name required"}), 400
    cur_qty = _parse_float(data.get('current_quantity', 0), default=0.0)
    min_qty = _parse_float(data.get('minimum_quantity', 0), default=0.0)
    buy_pr  = _parse_float(data.get('purchase_price', 0), default=0.0)
    sell_pr = _parse_float(data.get('selling_price', 0), default=0.0)
    if cur_qty is None or min_qty is None or buy_pr is None or sell_pr is None:
        return jsonify({"success": False, "message": "Quantities and prices must be valid numbers"}), 400
    if cur_qty < 0 or min_qty < 0 or buy_pr < 0 or sell_pr < 0:
        return jsonify({"success": False, "message": "Quantities and prices cannot be negative"}), 400
    try:
        item = StockItem(
            user_id=str(data['user_id']).strip(), product_name=str(data['product_name']).strip(),
            hsn_code=str(data.get('hsn_code', '')).strip(), unit=str(data.get('unit', 'piece')).strip() or 'piece',
            current_quantity=cur_qty,
            minimum_quantity=min_qty,
            purchase_price=buy_pr,
            selling_price=sell_pr)
        db.session.add(item)
        db.session.commit()
        return jsonify({"success": True, "message": "Stock item added", "id": item.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/inventory/stock-in', methods=['POST'])
def stock_in():
    data = request.json or {}
    item_id  = _parse_int(data.get('item_id'))
    qty      = _parse_float(data.get('quantity', 0), default=0.0)
    user_id  = data.get('user_id')
    if not item_id or qty is None or qty <= 0:
        return jsonify({"success": False, "message": "item_id and positive quantity required"}), 400
    mv_date = _parse_date(data.get('date'), default=date.today())
    item = db.session.get(StockItem, item_id)
    if not item:
        return jsonify({"success": False, "message": "Stock item not found"}), 404
    try:
        item.current_quantity += qty
        mv = StockMovement(stock_item_id=item.id, user_id=user_id or item.user_id,
                           movement_type='stock_in', quantity=qty,
                           note=str(data.get('note', '')).strip(),
                           movement_date=mv_date)
        db.session.add(mv)
        db.session.commit()
        return jsonify({"success": True, "message": f"Stock updated. New qty: {item.current_quantity}"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/inventory/stock-out', methods=['POST'])
def stock_out():
    data = request.json or {}
    item_id = _parse_int(data.get('item_id'))
    qty     = _parse_float(data.get('quantity', 0), default=0.0)
    user_id = data.get('user_id')
    if not item_id or qty is None or qty <= 0:
        return jsonify({"success": False, "message": "item_id and positive quantity required"}), 400
    mv_date = _parse_date(data.get('date'), default=date.today())
    item = db.session.get(StockItem, item_id)
    if not item:
        return jsonify({"success": False, "message": "Stock item not found"}), 404
    if qty > item.current_quantity:
        return jsonify({"success": False, "message": f"Insufficient stock. Available: {item.current_quantity} {item.unit}"}), 400
    try:
        item.current_quantity -= qty
        mv = StockMovement(stock_item_id=item.id, user_id=user_id or item.user_id,
                           movement_type='stock_out', quantity=qty,
                           note=str(data.get('note', '')).strip(),
                           movement_date=mv_date)
        db.session.add(mv)
        db.session.commit()
        return jsonify({"success": True, "message": f"Stock deducted. New qty: {item.current_quantity}"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/inventory/<int:iid>/movements', methods=['GET'])
def get_stock_movements(iid):
    item = db.session.get(StockItem, iid)
    if not item:
        return jsonify({"success": False, "message": "Stock item not found"}), 404
    movements = StockMovement.query.filter_by(stock_item_id=iid).order_by(
        StockMovement.movement_date.desc(), StockMovement.id.desc()).all()
    return jsonify({"success": True, "product_name": item.product_name, "unit": item.unit,
                    "movements": [{"id": m.id, "type": m.movement_type, "quantity": m.quantity,
                                   "note": m.note or '', "date": m.movement_date.isoformat()} for m in movements]}), 200


@app.route('/api/inventory/<int:iid>', methods=['DELETE'])
def delete_stock_item(iid):
    item = db.session.get(StockItem, iid)
    if not item:
        return jsonify({"success": False, "message": "Stock item not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and item.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        StockMovement.query.filter_by(stock_item_id=iid).delete()
        db.session.delete(item)
        db.session.commit()
        return jsonify({"success": True, "message": "Stock item deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/inventory/low-stock', methods=['GET'])
def get_low_stock():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    items = StockItem.query.filter(
        StockItem.user_id == user_id,
        StockItem.current_quantity <= StockItem.minimum_quantity
    ).all()
    return jsonify({"success": True, "items": [
        {"id": i.id, "product_name": i.product_name, "current_quantity": i.current_quantity,
         "minimum_quantity": i.minimum_quantity, "unit": i.unit} for i in items
    ]}), 200


# ============================================================
# REST API — Profit & Loss
# ============================================================

@app.route('/api/profit-loss', methods=['GET'])
def get_profit_loss():
    user_id = request.args.get('user_id')
    month   = request.args.get('month')  # YYYY-MM
    if not user_id or not month:
        return jsonify({"success": False, "message": "user_id and month required"}), 400
    try:
        y, m = int(month.split('-')[0]), int(month.split('-')[1])
    except (ValueError, IndexError):
        return jsonify({"success": False, "message": "Invalid month"}), 400

    sales = Sale.query.filter(Sale.user_id == user_id,
        extract('year', Sale.sale_date) == y,
        extract('month', Sale.sale_date) == m).all()
    total_sales = sum(s.amount for s in sales)
    total_gst   = sum(s.gst_amount for s in sales)

    expenses = Expense.query.filter(Expense.user_id == user_id,
        extract('year', Expense.expense_date) == y,
        extract('month', Expense.expense_date) == m).all()
    total_expenses = sum(e.amount for e in expenses)

    # Expenses by category
    categories = {}
    for e in expenses:
        categories[e.category] = categories.get(e.category, 0) + e.amount

    gross_profit = total_sales - total_expenses
    net_profit   = gross_profit - total_gst

    # 6-month chart
    today = datetime.now()
    chart_data = []
    for i in range(5, -1, -1):
        cm = today.month - i
        cy = today.year
        if cm <= 0: cm += 12; cy -= 1
        m_sales = sum(s.amount for s in Sale.query.filter(
            Sale.user_id == user_id,
            extract('year', Sale.sale_date) == cy,
            extract('month', Sale.sale_date) == cm).all())
        m_exp   = sum(e.amount for e in Expense.query.filter(
            Expense.user_id == user_id,
            extract('year', Expense.expense_date) == cy,
            extract('month', Expense.expense_date) == cm).all())
        chart_data.append({"month": datetime(cy, cm, 1).strftime('%b %Y'),
                            "income": m_sales, "expenses": m_exp})

    return jsonify({"success": True,
        "total_sales": total_sales, "total_gst": total_gst,
        "total_expenses": total_expenses, "expense_by_category": categories,
        "gross_profit": gross_profit, "net_profit": net_profit,
        "chart_data": chart_data}), 200


# ============================================================
# REST API — Cash Book
# ============================================================

@app.route('/api/cashbook', methods=['GET'])
def get_cashbook():
    user_id    = request.args.get('user_id')
    entry_date = (request.args.get('date') or '').strip() or date.today().isoformat()
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    d = _parse_date(entry_date, default=date.today())
    entries = CashBook.query.filter_by(user_id=user_id, entry_date=d)\
        .order_by(CashBook.created_at.desc(), CashBook.id.desc()).all()
    cash_in  = sum(e.amount for e in entries if e.entry_type == 'cash_in')
    cash_out = sum(e.amount for e in entries if e.entry_type == 'cash_out')
    return jsonify({"success": True,
        "date": d.isoformat(), "cash_in": cash_in, "cash_out": cash_out,
        "closing_balance": cash_in - cash_out,
        "entries": [{"id": e.id, "type": e.entry_type, "amount": e.amount,
                     "description": e.description or '', "payment_mode": e.payment_mode,
                     "date": e.entry_date.isoformat()} for e in entries]}), 200


@app.route('/api/cashbook/add', methods=['POST'])
def add_cashbook_entry():
    data = request.json or {}
    required = ['user_id', 'type', 'amount']
    if not all(k in data and str(data[k]).strip() != '' for k in required):
        return jsonify({"success": False, "message": "Missing required fields"}), 400
    if data['type'] not in ('cash_in', 'cash_out'):
        return jsonify({"success": False, "message": "type must be cash_in or cash_out"}), 400
    amount = _parse_float(data['amount'])
    if amount is None or amount <= 0:
        return jsonify({"success": False, "message": "Amount must be a positive number"}), 400
    entry_date = _parse_date(data.get('date'), default=date.today())
    try:
        entry = CashBook(user_id=str(data['user_id']).strip(), entry_type=data['type'],
                         amount=amount,
                         description=str(data.get('description', '')).strip(),
                         payment_mode=str(data.get('payment_mode', 'cash')).strip() or 'cash',
                         entry_date=entry_date)
        db.session.add(entry)
        db.session.commit()
        return jsonify({"success": True, "id": entry.id, "message": "Entry added successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/cashbook/<int:eid>', methods=['DELETE'])
def delete_cashbook_entry(eid):
    entry = db.session.get(CashBook, eid)
    if not entry:
        return jsonify({"success": False, "message": "Entry not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and entry.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        db.session.delete(entry)
        db.session.commit()
        return jsonify({"success": True, "message": "Entry deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/cashbook/summary', methods=['GET'])
def cashbook_monthly_summary():
    user_id = request.args.get('user_id')
    month   = request.args.get('month', date.today().strftime('%Y-%m'))
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    try:
        y, m = month.split('-')
        entries = CashBook.query.filter(CashBook.user_id == user_id,
            extract('year', CashBook.entry_date) == int(y),
            extract('month', CashBook.entry_date) == int(m)).all()
        total_in  = sum(e.amount for e in entries if e.entry_type == 'cash_in')
        total_out = sum(e.amount for e in entries if e.entry_type == 'cash_out')
        return jsonify({"success": True, "month": month,
            "total_in": total_in, "total_out": total_out,
            "net": total_in - total_out}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# REST API — Payment Reminders
# ============================================================

@app.route('/api/reminders', methods=['GET'])
def get_reminders():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "user_id required"}), 400
    today_date = date.today()
    reminders = PaymentReminder.query.filter(
        PaymentReminder.user_id == user_id,
        PaymentReminder.status != 'paid'
    ).order_by(PaymentReminder.due_date).all()
    # Auto-update overdue
    for r in reminders:
        if r.due_date < today_date and r.status == 'pending':
            r.status = 'overdue'
    db.session.commit()
    return jsonify({"success": True, "reminders": [
        {"id": r.id,
         "customer_name": r.customer.name if r.customer else "—",
         "amount_due": r.amount_due,
         "due_date": r.due_date.isoformat(),
         "status": r.status, "note": r.note or '',
         "days_diff": (r.due_date - today_date).days}
        for r in reminders
    ]}), 200


@app.route('/api/reminders/add', methods=['POST'])
def add_reminder():
    data = request.json or {}
    required = ['user_id', 'amount_due', 'due_date']
    if not all(k in data and str(data[k]).strip() != '' for k in required):
        return jsonify({"success": False, "message": "Missing required fields"}), 400
    amount_due = _parse_float(data['amount_due'])
    due_date = _parse_date(data['due_date'])
    if amount_due is None or amount_due <= 0:
        return jsonify({"success": False, "message": "amount_due must be a positive number"}), 400
    if not due_date:
        return jsonify({"success": False, "message": "Invalid due_date format"}), 400
    cid = _parse_int(data.get('customer_id'))
    if data.get('customer_id') and cid is None:
        return jsonify({"success": False, "message": "Invalid customer_id"}), 400
    if cid is not None and not db.session.get(Customer, cid):
        return jsonify({"success": False, "message": "Customer not found"}), 404
    try:
        status = 'overdue' if due_date < date.today() else 'pending'
        r = PaymentReminder(user_id=str(data['user_id']).strip(),
                            customer_id=cid,
                            amount_due=amount_due,
                            due_date=due_date,
                            status=status,
                            note=str(data.get('note', '')).strip())
        db.session.add(r)
        db.session.commit()
        return jsonify({"success": True, "id": r.id, "message": "Reminder added"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/reminders/<int:rid>/mark-paid', methods=['POST'])
def mark_reminder_paid(rid):
    r = db.session.get(PaymentReminder, rid)
    if not r:
        return jsonify({"success": False, "message": "Reminder not found"}), 404
    r.status = 'paid'
    try:
        db.session.commit()
        return jsonify({"success": True, "message": "Marked as paid"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/reminders/<int:rid>', methods=['DELETE'])
def delete_reminder(rid):
    r = db.session.get(PaymentReminder, rid)
    if not r:
        return jsonify({"success": False, "message": "Reminder not found"}), 404
    user_id = request.args.get('user_id')
    if user_id and r.user_id != user_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    try:
        db.session.delete(r)
        db.session.commit()
        return jsonify({"success": True, "message": "Reminder deleted"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# REST API — Deadlines (data API only — no separate page)
# ============================================================

@app.route('/api/deadlines', methods=['GET'])
def get_deadlines():
    deadlines = Deadline.query.all()
    return jsonify({"success": True, "deadlines": [
        {"return_name": d.return_name, "applicable_to": d.applies_to,
         "frequency": d.frequency, "due_day": d.due_day} for d in deadlines
    ]}), 200


# ============================================================
# Init
# ============================================================

with app.app_context():
    db.create_all()
    seed_data()


if __name__ == '__main__':
    app.run(debug=True, port=5000)
