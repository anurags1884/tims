from datetime import datetime
from extensions import db


class Course(db.Model):
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    duration_weeks = db.Column(db.Integer, default=4)
    fee = db.Column(db.Numeric(10, 2), default=0)
    trainer_id = db.Column(db.Integer, db.ForeignKey('trainers.id', ondelete='SET NULL'), nullable=True)
    capacity = db.Column(db.Integer, default=30)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    enrollments = db.relationship('Enrollment', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    requests = db.relationship('CourseRequest', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    attendance_records = db.relationship('Attendance', backref='course', lazy='dynamic', cascade='all, delete-orphan')
    progress_records = db.relationship('Progress', backref='course', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def enrolled_count(self):
        return self.enrollments.filter_by(status='active').count()

    @property
    def seats_left(self):
        return max(self.capacity - self.enrolled_count, 0)

    def __repr__(self):
        return f'<Course {self.name}>'


class Enrollment(db.Model):
    __tablename__ = 'enrollments'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.Enum('active', 'completed', 'dropped', name='enrollment_status'), default='active')
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', name='uq_student_course'),)

    def __repr__(self):
        return f'<Enrollment student={self.student_id} course={self.course_id}>'


class CourseRequest(db.Model):
    __tablename__ = 'course_requests'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.Enum('pending', 'approved', 'rejected', name='course_request_status'), default='pending')
    message = db.Column(db.String(255))
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)
    responded_at = db.Column(db.DateTime)
    responded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    def __repr__(self):
        return f'<CourseRequest student={self.student_id} course={self.course_id} {self.status}>'
