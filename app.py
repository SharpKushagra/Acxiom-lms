from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import date, timedelta, datetime
from sqlalchemy import func

from models import db, User, Item, Issue, Membership, IssueRequest
from config import Config

FINE_PER_DAY = 5   # ₹5 per overdue day

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    return app

app = create_app()

# ----------------- helpers -----------------
def login_required(fn):
    def wrapper(*a, **k):
        if "uid" not in session:
            return redirect(url_for("login", role="user"))
        return fn(*a, **k)
    wrapper.__name__ = fn.__name__
    return wrapper

def admin_required(fn):
    def wrapper(*a, **k):
        if session.get("role") != "admin":
            flash("Admin access required.", "error")
            return redirect(url_for("home"))
        return fn(*a, **k)
    wrapper.__name__ = fn.__name__
    return wrapper

# ==============================================================
#                    AUTH / HOME / CHART / MENUS
# ==============================================================

@app.route("/")
def root():
    return redirect(url_for("login", role="user"))

@app.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    role = "admin" if role == "admin" else "user"
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.active and check_password_hash(user.password_hash, password) and user.role == role:
            session["uid"], session["username"], session["role"] = user.id, user.username, user.role
            return redirect(url_for("home"))
        flash("Invalid credentials or role.", "error")
    return render_template("login.html", role=role)

@app.route("/logout")
def logout():
    session.clear()
    return render_template("logged_out.html")  # explicit page

@app.route("/home")
@login_required
def home():
    categories = [
        ("SC(B/M)000001", "SC(B/M)000004", "Science"),
        ("EC(B/M)000001", "EC(B/M)000004", "Economics"),
        ("FC(B/M)000001", "FC(B/M)000004", "Fiction"),
        ("CH(B/M)000001", "CH(B/M)000004", "Children"),
        ("PD(B/M)000001", "PD(B/M)000004", "Personal Development"),
    ]
    template = "admin_home.html" if session.get("role") == "admin" else "user_home.html"
    return render_template(template, categories=categories)

@app.route("/chart")
@login_required
def chart():
    return render_template("chart.html")

@app.route("/transactions")
@login_required
def transactions_menu():
    return render_template("transactions/menu.html")

@app.route("/reports")
@login_required
def reports_menu():
    return render_template("reports/menu.html")

@app.route("/maintenance")
@login_required
@admin_required
def maintenance_menu():
    return render_template("maintenance/menu.html")

# ==============================================================
#                    TRANSACTIONS (already working)
# ==============================================================

@app.route("/transactions/availability", methods=["GET", "POST"])
@login_required
def availability():
    titles = sorted({i.title for i in Item.query.filter_by(item_type="BOOK").all()})
    authors = sorted({i.author for i in Item.query.filter_by(item_type="BOOK").all()})

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        if not title and not author:
            flash("Please select either Book Name or Author.", "error")
            return render_template("transactions/availability.html", titles=titles, authors=authors)

        q = Item.query.filter_by(item_type="BOOK")
        if title:
            q = q.filter(Item.title == title)
        if author:
            q = q.filter(Item.author == author)
        results = q.order_by(Item.title).all()
        return render_template("transactions/availability_results.html", rows=results)

    return render_template("transactions/availability.html", titles=titles, authors=authors)

@app.post("/transactions/availability/select")
@login_required
def availability_select():
    selected = request.form.get("selected_item_id")
    if not selected:
        flash("Please select a book to issue (radio button).", "error")
        return redirect(url_for("availability"))
    return redirect(url_for("issue_book", item_id=int(selected)))

@app.route("/transactions/issue/<int:item_id>", methods=["GET", "POST"])
@login_required
def issue_book(item_id):
    item = Item.query.get_or_404(item_id)

    if request.method == "POST":
        try:
            issue_date = datetime.strptime(request.form.get("issue_date"), "%Y-%m-%d").date()
            return_date = datetime.strptime(request.form.get("return_date"), "%Y-%m-%d").date()
        except Exception:
            flash("Invalid dates.", "error")
            return render_template("transactions/issue.html", item=item,
                                   issue_date=date.today(), return_date=date.today() + timedelta(days=15))

        if issue_date < date.today():
            flash("Issue Date cannot be less than today.", "error")
            return render_template("transactions/issue.html", item=item,
                                   issue_date=date.today(), return_date=date.today() + timedelta(days=15))
        if return_date > issue_date + timedelta(days=15):
            flash("Return Date cannot be more than 15 days from Issue Date.", "error")
            return render_template("transactions/issue.html", item=item,
                                   issue_date=issue_date, return_date=issue_date + timedelta(days=15))
        if not item.available:
            flash("Selected item is not available.", "error")
            return redirect(url_for("availability"))

        issue = Issue(
            item=item,
            issued_by_user_id=session["uid"],
            issue_date=issue_date,
            due_date=return_date,
            remarks=(request.form.get("remarks", "").strip() or None),
            status="ISSUED"
        )
        item.available = False
        db.session.add(issue)
        db.session.commit()
        return redirect(url_for("confirm", msg="Book issued successfully."))

    default_issue = date.today()
    default_return = default_issue + timedelta(days=15)
    return render_template("transactions/issue.html", item=item,
                           issue_date=default_issue, return_date=default_return)

@app.route("/transactions/return", methods=["GET", "POST"])
@login_required
def return_book():
    open_issues = Issue.query.filter_by(status="ISSUED").all()
    serials = [(iss.item.serial_no, f"{iss.item.title} ({iss.item.serial_no})") for iss in open_issues]

    selected_serial = request.form.get("serial_no") if request.method == "POST" else None
    issue_record = None
    if selected_serial:
        issue_record = Issue.query.join(Item).filter(
            Issue.status == "ISSUED", Item.serial_no == selected_serial
        ).first()

    if request.method == "POST" and request.form.get("action") == "confirm":
        if not issue_record:
            flash("Please select a Serial No.", "error")
            return render_template("transactions/return.html", serials=serials)

        try:
            actual = datetime.strptime(request.form.get("actual_return_date"), "%Y-%m-%d").date()
        except Exception:
            flash("Please provide Actual Return Date.", "error")
            return render_template("transactions/return.html", serials=serials, issue=issue_record)

        delay = (actual - issue_record.due_date).days
        issue_record.actual_return_date = actual
        issue_record.fine_calculated = max(0, delay * FINE_PER_DAY)
        db.session.commit()
        return redirect(url_for("pay_fine", issue_id=issue_record.id))

    return render_template("transactions/return.html", serials=serials, issue=issue_record)

@app.route("/transactions/pay-fine/<int:issue_id>", methods=["GET", "POST"])
@login_required
def pay_fine(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    item = issue.item

    if request.method == "POST":
        paid = request.form.get("fine_paid") == "on"
        remarks = request.form.get("remarks", "").strip() or None

        if issue.fine_calculated > 0 and not paid:
            flash("Fine is pending. Please check 'Fine Paid' to complete return.", "error")
            return render_template("transactions/pay_fine.html", issue=issue, item=item)

        issue.fine_paid = paid or (issue.fine_calculated == 0)
        issue.status = "RETURNED"
        item.available = True
        issue.remarks = remarks
        db.session.commit()
        return redirect(url_for("confirm", msg="Return completed."))

    return render_template("transactions/pay_fine.html", issue=issue, item=item)

# ==============================================================
#                             REPORTS
# ==============================================================

@app.route("/reports/books")
@login_required
def reports_books():
    rows = Item.query.filter_by(item_type="BOOK").order_by(Item.category, Item.title).all()
    return render_template("reports/books.html", rows=rows)

@app.route("/reports/movies")
@login_required
def reports_movies():
    rows = Item.query.filter_by(item_type="MOVIE").order_by(Item.category, Item.title).all()
    return render_template("reports/movies.html", rows=rows)

@app.route("/reports/memberships")
@login_required
def reports_memberships():
    pending_by_member = {
        m.membership_no: (
            db.session.query(func.coalesce(func.sum(Issue.fine_calculated), 0))
            .filter(Issue.membership_no == m.membership_no, Issue.fine_paid == False).scalar()
        )
        for m in Membership.query.all()
    }
    rows = Membership.query.order_by(Membership.membership_no).all()
    return render_template("reports/memberships.html", rows=rows, pending=pending_by_member)

@app.route("/reports/active")
@login_required
def reports_active():
    rows = Issue.query.filter_by(status="ISSUED").all()
    return render_template("reports/active_issues.html", rows=rows)

@app.route("/reports/overdues")
@login_required
def reports_overdues():
    today = date.today()
    rows = Issue.query.filter(Issue.status == "ISSUED", Issue.due_date < today).all()
    return render_template("reports/overdues.html", rows=rows)

@app.route("/reports/issue-requests")
@login_required
def reports_issue_requests():
    rows = IssueRequest.query.order_by(IssueRequest.requested_date.desc()).all()
    return render_template("reports/issue_requests.html", rows=rows)

# ==============================================================
#                       MAINTENANCE (ADMIN)
# ==============================================================

# -- utils --
def next_membership_no():
    last = db.session.query(Membership).order_by(Membership.id.desc()).first()
    n = 1 if not last else last.id + 1
    return f"M{n:04d}"

def next_serial_no(item_type, category_hint="B"):
    # simple incremental serial
    prefix = "B" if item_type == "BOOK" else "M"
    last = db.session.query(Item).filter_by(item_type=item_type).order_by(Item.id.desc()).first()
    n = 1 if not last else last.id + 1
    return f"{category_hint}({prefix}){n:06d}"

# ---- Add Membership ----
@app.route("/maintenance/membership/add", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_membership_add():
    if request.method == "POST":
        first = request.form.get("first_name", "").strip()
        last = request.form.get("last_name", "").strip()
        contact_name = request.form.get("contact_name", "").strip()
        address = request.form.get("contact_address", "").strip()
        aadhar = request.form.get("aadhar_no", "").strip()
        start = request.form.get("start_date")
        tenure = request.form.get("tenure", "6")  # '6' '12' '24'

        if not all([first, last, contact_name, address, aadhar, start, tenure]):
            flash("All fields are required.", "error")
            return render_template("maintenance/membership_add.html")

        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        months = {"6": 6, "12": 12, "24": 24}[tenure]
        end_date = start_date + timedelta(days=30 * months)

        mem = Membership(
            membership_no=next_membership_no(),
            member_name=f"{first} {last}",
            contact_number=contact_name,
            contact_address=address,
            aadhar_no=aadhar,
            start_date=start_date,
            end_date=end_date,
            status="ACTIVE",
        )
        db.session.add(mem)
        db.session.commit()
        return redirect(url_for("confirm", msg="Membership added."))
    return render_template("maintenance/membership_add.html")

# ---- Update Membership ----
@app.route("/maintenance/membership/update", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_membership_update():
    if request.method == "POST":
        mno = request.form.get("membership_no", "").strip()
        start = request.form.get("start_date")
        end = request.form.get("end_date")
        action = request.form.get("action")  # 'extend' or 'remove'
        tenure = request.form.get("tenure", "6")

        mem = Membership.query.filter_by(membership_no=mno).first()
        if not mem:
            flash("Membership Number is required and must exist.", "error")
            return render_template("maintenance/membership_update.html")

        if action == "remove":
            mem.status = "INACTIVE"
        else:
            # extend
            months = {"6": 6, "12": 12, "24": 24}[tenure]
            mem.end_date = mem.end_date + timedelta(days=30 * months)
            if start:
                mem.start_date = datetime.strptime(start, "%Y-%m-%d").date()
            if end:
                mem.end_date = datetime.strptime(end, "%Y-%m-%d").date()
        db.session.commit()
        return redirect(url_for("confirm", msg="Membership updated."))
    return render_template("maintenance/membership_update.html")

# ---- Add Book/Movie ----
@app.route("/maintenance/item/add", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_item_add():
    if request.method == "POST":
        i_type = request.form.get("type", "BOOK")  # BOOK/MOVIE
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        proc = request.form.get("procured_on")
        qty = int(request.form.get("qty", "1"))

        if not all([i_type, title, author, category, proc]) or qty < 1:
            flash("All fields are required.", "error")
            return render_template("maintenance/item_add.html")

        procured_on = datetime.strptime(proc, "%Y-%m-%d").date()

        created = 0
        for _ in range(qty):
            serial = next_serial_no(i_type, category_hint=category[:2].upper() or "XX")
            item = Item(
                item_type=i_type, serial_no=serial, code=serial,
                title=title, author=author, category=category,
                available=True, procured_on=procured_on
            )
            db.session.add(item)
            created += 1
        db.session.commit()
        return redirect(url_for("confirm", msg=f"{created} {'item' if created==1 else 'items'} added."))
    return render_template("maintenance/item_add.html")

# ---- Update Book/Movie ----
@app.route("/maintenance/item/update", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_item_update():
    if request.method == "POST":
        i_type = request.form.get("type", "BOOK")
        title = request.form.get("title", "").strip()
        serial = request.form.get("serial", "").strip()
        status = request.form.get("status", "AVAILABLE")  # AVAILABLE/ISSUED
        proc = request.form.get("procured_on")

        if not all([i_type, (title or serial), status, proc]):
            flash("All fields are required.", "error")
            return render_template("maintenance/item_update.html")

        q = Item.query.filter_by(item_type=i_type)
        if serial:
            item = q.filter_by(serial_no=serial).first()
        else:
            item = q.filter_by(title=title).first()

        if not item:
            flash("Item not found.", "error")
            return render_template("maintenance/item_update.html")

        item.available = (status == "AVAILABLE")
        item.procured_on = datetime.strptime(proc, "%Y-%m-%d").date()
        db.session.commit()
        return redirect(url_for("confirm", msg="Item updated."))
    return render_template("maintenance/item_update.html")

# ---- User Management: Add ----
@app.route("/maintenance/user/add", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_user_add():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        is_admin = request.form.get("is_admin") == "on"
        is_active = request.form.get("is_active") == "on"
        if not username:
            flash("Name is mandatory.", "error")
            return render_template("maintenance/user_add.html")

        if User.query.filter_by(username=username).first():
            flash("User already exists.", "error")
            return render_template("maintenance/user_add.html")

        pwd = username  # simple demo rule: password same as username
        user = User(username=username,
                    password_hash=generate_password_hash(pwd),
                    role=("admin" if is_admin else "user"),
                    active=is_active)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for("confirm", msg="User added."))
    return render_template("maintenance/user_add.html")

# ---- User Management: Update (existing) ----
@app.route("/maintenance/user/update", methods=["GET", "POST"])
@login_required
@admin_required
def maintenance_user_update():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        is_admin = request.form.get("is_admin") == "on"
        is_active = request.form.get("is_active") == "on"

        user = User.query.filter_by(username=username).first()
        if not user:
            flash("User not found.", "error")
            return render_template("maintenance/user_update.html")

        user.role = "admin" if is_admin else "user"
        user.active = is_active
        db.session.commit()
        return redirect(url_for("confirm", msg="User updated."))
    return render_template("maintenance/user_update.html")

# ==============================================================
#                     CANCEL / CONFIRMATION PAGES
# ==============================================================

@app.route("/cancel")
@login_required
def cancel():
    return render_template("cancel.html")

@app.route("/confirm")
@login_required
def confirm():
    msg = request.args.get("msg", "Transaction completed successfully.")
    return render_template("confirm.html", msg=msg)

# ------------- Bootstrap -------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
