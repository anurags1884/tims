# Training Institute Management System

A complete role-based training institute management system built with **Flask**,
**MySQL** (via XAMPP/phpMyAdmin), **Bootstrap 5**, and **Chart.js**.

Three roles are fully implemented end-to-end: **Director** (admin), **Trainer**, and
**Student** — each with their own dashboard, workflows, and permissions.

---

## ✨ Features

- Secure auth (bcrypt password hashing, Flask-Login sessions, CSRF protection)
- Role-based access control (Director / Trainer / Student)
- Trainer self-registration with Director approval workflow
- Director: dashboards with live charts, manage trainers/students/courses,
  approvals inbox, reports, CSV export
- Trainer: manage assigned courses, approve/reject student enrollment requests,
  mark & review attendance, approve student leave, request own leave, monitor
  student progress and update marks/completion
- Student: browse & request courses, track attendance/progress/completion,
  request leave, view notifications
- In-app notification system for approvals, enrollments, attendance, and leave
- Search & filter on all major tables, CSV export for students/courses
- "Forgot password" flow (shows the reset link on-screen since no SMTP server
  is configured in this local/XAMPP setup — see note below)
- Responsive, modern Bootstrap 5 UI with a custom design system (not default
  Bootstrap theme), sidebar navigation, and Chart.js graphs

---

## 🧰 Tech Stack

| Layer      | Technology                                   |
|------------|-----------------------------------------------|
| Backend    | Python 3.10+, Flask 3                         |
| ORM        | Flask-SQLAlchemy (MySQL via PyMySQL driver)   |
| Auth       | Flask-Login + Flask-Bcrypt                    |
| Forms      | Flask-WTF / WTForms (with CSRF protection)    |
| Frontend   | Jinja2 templates, Bootstrap 5, Chart.js, vanilla JS |
| Database   | MySQL (XAMPP + phpMyAdmin)                    |

---

## 📁 Project Structure

```
training_institute/
├── app.py                 # Application factory + entry point
├── config.py               # Configuration (reads .env)
├── extensions.py           # Shared Flask extension instances
├── forms.py                 # WTForms form definitions
├── utils.py                  # role_required decorator, CSV export helper
├── seed.py                    # Seeds Director + demo trainer/students/courses
├── requirements.txt
├── .env.example
├── database/
│   └── schema.sql          # Manual MySQL schema (phpMyAdmin import)
├── models/                  # SQLAlchemy models
├── routes/                  # Blueprints: auth, director, trainer, student, common
├── templates/                # Jinja2 templates (Bootstrap 5)
└── static/
    ├── css/style.css
    └── js/main.js
```

---

## 🚀 Setup Instructions (XAMPP + MySQL)

### 1. Start MySQL in XAMPP

Open the **XAMPP Control Panel** and start the **Apache** and **MySQL** modules.

### 2. Create the database

Open **phpMyAdmin** (`http://localhost/phpmyadmin`) and either:

- **Option A (recommended):** Just create an empty database named
  `training_institute_db` — the Flask app will create all tables automatically.
- **Option B (manual):** Import `database/schema.sql` directly via phpMyAdmin's
  **Import** tab, which creates the database and all tables for you.

### 3. Set up the Python environment

```bash
cd training_institute
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and adjust if your MySQL credentials differ from
the XAMPP defaults (root user, no password):

```bash
cp .env.example .env
```

```ini
FLASK_ENV=development
SECRET_KEY=change-this-to-a-random-secret-key
DB_USER=root
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=3306
DB_NAME=training_institute_db
```

### 5. Create tables + seed demo data

```bash
flask --app app init-db
flask --app app seed
```

This creates a Director account and a few demo trainers/students/courses so
you can explore the app immediately:

| Role     | Email                     | Password       |
|----------|---------------------------|-----------------|
| Director | director@institute.com    | Director@123    |
| Trainer  | trainer@institute.com     | Trainer@123     |
| Student  | priya@student.com         | Student@123     |

### 6. Run the app

```bash
flask --app app run --debug
```

Visit **http://localhost:5000** and log in with any of the accounts above.

---

## 🔑 How the roles connect

- **Student registration** is auto-approved; **Trainer registration** requires
  Director approval (via the **Approvals** page) before the trainer can log in.
- Students **request** enrollment in a course → the assigned **Trainer**
  approves/rejects it → an active `Enrollment` + `Progress` record is created.
- Students **request leave** → their course **Trainer(s)** approve/reject it.
- Trainers **request leave** → the **Director** approves/rejects it.
- Trainers mark daily **attendance** and update **progress** (marks +
  completion %) for students in their own courses only.
- The Director can see and manage everything institute-wide, plus reports and
  CSV exports.

## 📝 Notes on "Forgot Password"

This is a local XAMPP setup with no SMTP/mail server configured. Rather than
silently failing, the **Forgot Password** flow generates a real, time-limited
reset token and displays the reset link directly on the page instead of
emailing it. In a production deployment, wire up `Flask-Mail` (or any SMTP
provider) in `routes/auth.py`'s `forgot_password()` view to email the link
instead.

## 🛠 Troubleshooting

- **`Can't connect to MySQL server`**: Make sure MySQL is running in XAMPP and
  that `DB_HOST`/`DB_PORT`/`DB_USER`/`DB_PASSWORD` in `.env` match your setup.
- **`Unknown database 'training_institute_db'`**: Create the empty database in
  phpMyAdmin first (Option A above), then run `flask --app app init-db`.
- **Trainer can't log in after registering**: That's expected — trainer
  accounts need Director approval first. Log in as the Director and approve
  them from the **Approvals** page.
