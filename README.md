Acxiom Library Management System (LMS)

A Flask-based Library Management System built for Acxiom Consultancy project.
It supports user & admin roles, book/movie management, membership tracking, transactions, and reporting.

Features

User:

Login & Logout (role-based authentication).

Browse categories of books/movies.

Check availability of books by name or author.

Issue & return books with date validation.

Automatic fine calculation (₹5 per overdue day).

Pay fines (with enforcement if pending).

View Active Issues, Overdue Returns, Membership details, Pending Issue Requests.

Admin:

Manage memberships (Add, Update, Remove, Extend).

Manage books & movies (Add, Update, Status, Quantity).

Manage users (Activate/Deactivate, Admin role assignment).

Access reports:

Master List of Books

Master List of Movies

Master List of Memberships

Active Issues

Overdue Returns

Issue Requests

Maintenance dashboard for housekeeping.

Project Structure

acxiom_lms/

app.py : Main Flask application

config.py : Configuration (DB, Secret Key)

models.py : SQLAlchemy models

seed.py : DB seeding script

requirements.txt : Dependencies

lms.db : SQLite database (auto-created)

templates/ : HTML templates (Jinja2)
auth : Login, logout
maintenance : Membership, book/movie, user management
reports : All reports
transactions : Availability, issue, return, fines

static/ : CSS, JS, images

Installation & Setup

Clone the repository:
git clone https://github.com/SharpKushagra/Acxiom-lms.git
