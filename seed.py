from app import create_app
from models import db, User, Item, Membership, IssueRequest
from werkzeug.security import generate_password_hash
from datetime import date, timedelta

app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()

    # users
    db.session.add(User(username="adm",  password_hash=generate_password_hash("adm"),  role="admin"))
    db.session.add(User(username="user", password_hash=generate_password_hash("user"), role="user"))

    # memberships
    m1 = Membership(
        membership_no="M0001", member_name="Alice", email="alice@example.com",
        contact_number="9999999999", contact_address="221B Baker Street",
        aadhar_no="1234-5678-9012",
        start_date=date.today(), end_date=date.today()+timedelta(days=180)
    )
    m2 = Membership(
        membership_no="M0002", member_name="Bob", email="bob@example.com",
        contact_number="8888888888", contact_address="742 Evergreen Terrace",
        aadhar_no="2345-6789-0123",
        start_date=date.today(), end_date=date.today()+timedelta(days=365)
    )
    db.session.add_all([m1, m2])

    # books
    books = [
        ("BOOK","SC(B)000001","A Brief History of Time","Stephen Hawking","Science", 450.0, date(2024,5,1)),
        ("BOOK","EC(B)000001","Wealth of Nations","Adam Smith","Economics", 300.0, date(2023,11,3)),
        ("BOOK","FC(B)000001","The Hobbit","J.R.R. Tolkien","Fiction", 280.0, date(2022,10,9)),
        ("BOOK","CH(B)000001","Matilda","Roald Dahl","Children", 200.0, date(2024,1,15)),
        ("BOOK","PD(B)000001","Atomic Habits","James Clear","Personal Development", 350.0, date(2024,2,2)),
    ]
    for t, code, title, author, cat, cost, when in books:
        db.session.add(Item(item_type=t, serial_no=code, code=code, title=title,
                            author=author, category=cat, available=True,
                            cost=cost, procured_on=when))

    # movies (for Master list of Movies)
    movies = [
        ("MOVIE","SC(M)000001","Interstellar","Christopher Nolan","Science", 1200.0, date(2023,6,1)),
        ("MOVIE","FC(M)000001","Spirited Away","Hayao Miyazaki","Fiction", 900.0, date(2022,12,20)),
    ]
    for t, code, title, author, cat, cost, when in movies:
        db.session.add(Item(item_type=t, serial_no=code, code=code, title=title,
                            author=author, category=cat, available=True,
                            cost=cost, procured_on=when))

    # sample pending requests
    db.session.add(IssueRequest(membership_no="M0001", item_id=2, requested_date=date.today(), status="PENDING"))
    db.session.add(IssueRequest(membership_no="M0002", item_id=6, requested_date=date.today()-timedelta(days=5), status="PENDING"))

    db.session.commit()
    print("✅ Database seeded successfully!")
    print("   Logins -> Admin: adm/adm | User: user/user")
