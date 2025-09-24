from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")  # 'admin' | 'user'
    active = db.Column(db.Boolean, nullable=False, default=True)     # for User Management

class Membership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    membership_no = db.Column(db.String(20), unique=True, nullable=False)
    member_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    contact_number = db.Column(db.String(30))
    contact_address = db.Column(db.Text)
    aadhar_no = db.Column(db.String(20))
    start_date = db.Column(db.Date, nullable=False, default=date.today)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="ACTIVE")

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_type = db.Column(db.String(10), nullable=False, default="BOOK")  # BOOK/MOVIE
    serial_no = db.Column(db.String(30), unique=True, nullable=False)
    code = db.Column(db.String(20))
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    available = db.Column(db.Boolean, nullable=False, default=True)
    cost = db.Column(db.Float, default=0.0)
    procured_on = db.Column(db.Date)

class Issue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    item = db.relationship("Item")
    issued_by_user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    issue_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    actual_return_date = db.Column(db.Date)
    remarks = db.Column(db.Text)
    fine_calculated = db.Column(db.Integer, nullable=False, default=0)
    fine_paid = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(20), nullable=False, default="ISSUED")  # ISSUED/RETURNED
    membership_no = db.Column(db.String(20))  # optional: link to member for reports

class IssueRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    membership_no = db.Column(db.String(20))
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"))
    item = db.relationship("Item")
    requested_date = db.Column(db.Date, nullable=False, default=date.today)
    fulfilled_date = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="PENDING")  # PENDING/FULFILLED/CANCELLED
