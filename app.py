
from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///finance.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    role = db.Column(db.String(20))
    status = db.Column(db.String(20), default="active")

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float)
    type = db.Column(db.String(10))
    category = db.Column(db.String(50))
    date = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.String(200))
    created_by = db.Column(db.Integer)

with app.app_context():
    db.create_all()

# ---------------- RBAC ----------------
# Role-based access control decorator
def check_role(roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            role = request.headers.get("role")
            if role not in roles:
                return {"error": "Unauthorized"}, 403
            return func(*args, **kwargs)
        return wrapper
    return decorator

# ---------------- USER APIs ----------------
@app.route("/users", methods=["POST"])
@check_role(["admin"])
def create_user():
    data = request.get_json() or {}
    if not data.get("name") or not data.get("email") or not data.get("role"):
        return {"error": "Missing fields"}, 400

    user = User(name=data["name"], email=data["email"], role=data["role"])
    db.session.add(user)
    db.session.commit()
    return {"message": "User created"}

@app.route("/users", methods=["GET"])
@check_role(["admin"])
def get_users():
    users = User.query.all()
    return [{"id": u.id, "name": u.name, "role": u.role, "status": u.status} for u in users]

# ---------------- TRANSACTION APIs ----------------
@app.route("/transactions", methods=["POST"])
@check_role(["admin"])
def create_transaction():
    data = request.get_json() or {}

    if data.get("amount", 0) <= 0:
        return {"error": "Invalid amount"}, 400
    if data.get("type") not in ["income", "expense"]:
        return {"error": "Invalid type"}, 400

    txn = Transaction(
        amount=data["amount"],
        type=data["type"],
        category=data.get("category"),
        description=data.get("description"),
        created_by=data.get("user_id")
    )

    db.session.add(txn)
    db.session.commit()
    return {"message": "Transaction created"}

@app.route("/transactions", methods=["GET"])
@check_role(["admin", "analyst"])
def get_transactions():
    query = Transaction.query

    # filters
    if request.args.get("type"):
        query = query.filter_by(type=request.args.get("type"))
    if request.args.get("category"):
        query = query.filter_by(category=request.args.get("category"))

    # date filter
    start = request.args.get("start_date")
    end = request.args.get("end_date")
    if start:
        query = query.filter(Transaction.date >= start)
    if end:
        query = query.filter(Transaction.date <= end)

    # pagination
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 5))

    txns = query.paginate(page=page, per_page=limit, error_out=False)

    return [{
        "id": t.id,
        "amount": t.amount,
        "type": t.type,
        "category": t.category
    } for t in txns.items]

@app.route("/transactions/<int:id>", methods=["PUT"])
@check_role(["admin"])
def update_transaction(id):
    txn = Transaction.query.get(id)
    if not txn:
        return {"error": "Not found"}, 404

    data = request.get_json() or {}
    txn.amount = data.get("amount", txn.amount)
    txn.type = data.get("type", txn.type)
    txn.category = data.get("category", txn.category)

    db.session.commit()
    return {"message": "Updated"}

@app.route("/transactions/<int:id>", methods=["DELETE"])
@check_role(["admin"])
def delete_transaction(id):
    txn = Transaction.query.get(id)
    if not txn:
        return {"error": "Not found"}, 404

    db.session.delete(txn)
    db.session.commit()
    return {"message": "Deleted"}

# ---------------- DASHBOARD ----------------
# Dashboard aggregation logic for income, expense, and analytics
@app.route("/dashboard", methods=["GET"])
@check_role(["admin", "analyst", "viewer"])
def dashboard():
    income = db.session.query(db.func.sum(Transaction.amount)).filter_by(type="income").scalar() or 0
    expense = db.session.query(db.func.sum(Transaction.amount)).filter_by(type="expense").scalar() or 0

    category_data = db.session.query(
        Transaction.category,
        db.func.sum(Transaction.amount)
    ).group_by(Transaction.category).all()

    recent = Transaction.query.order_by(Transaction.date.desc()).limit(5).all()

    return {
        "total_income": income,
        "total_expense": expense,
        "net_balance": income - expense,
        "category_breakdown": {c: float(a) for c, a in category_data},
        "recent_transactions": [
            {"amount": t.amount, "type": t.type, "category": t.category}
            for t in recent
        ]
    }

@app.route("/")
def home():
    return {"message": "Finance Backend Running"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=81)
