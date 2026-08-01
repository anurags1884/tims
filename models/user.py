from datetime import datetime
from flask_login import UserMixin
from extensions import db, bcrypt, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('director', 'trainer', 'student', name='user_role'), nullable=False)
    is_approved = db.Column(db.Boolean, default=False, nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    avatar = db.Column(db.String(255), default='default.png')
    reset_token = db.Column(db.String(200))
    reset_token_expiry = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One-to-one profile relationships
    trainer_profile = db.relationship('Trainer', backref='user', uselist=False, cascade='all, delete-orphan')
    student_profile = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    # ---- Password helpers ----
    def set_password(self, plain_password):
        self.password_hash = bcrypt.generate_password_hash(plain_password).decode('utf-8')

    def check_password(self, plain_password):
        return bcrypt.check_password_hash(self.password_hash, plain_password)

    # ---- Flask-Login required overrides ----
    def get_id(self):
        return str(self.id)

    @property
    def is_active(self):
        # Trainers must be approved by the Director before they can log in.
        if self.role == 'trainer':
            return self.is_approved and self.is_active_account
        return self.is_active_account

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class Trainer(db.Model):
    __tablename__ = 'trainers'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    specialization = db.Column(db.String(150))
    qualification = db.Column(db.String(150))
    bio = db.Column(db.Text)
    experience_years = db.Column(db.Integer, default=0)

    courses = db.relationship('Course', backref='trainer', lazy='dynamic')

    def __repr__(self):
        return f'<Trainer {self.id}>'


class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    enrollment_date = db.Column(db.DateTime, default=datetime.utcnow)
    guardian_name = db.Column(db.String(120))
    address = db.Column(db.String(255))

    enrollments = db.relationship('Enrollment', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    course_requests = db.relationship('CourseRequest', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    attendance_records = db.relationship('Attendance', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    progress_records = db.relationship('Progress', backref='student', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Student {self.id}>'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
