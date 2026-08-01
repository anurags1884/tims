from datetime import datetime
from extensions import db


class Progress(db.Model):
    __tablename__ = 'progress_tracking'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    marks = db.Column(db.Numeric(5, 2), default=0)
    completion_percentage = db.Column(db.Integer, default=0)
    remarks = db.Column(db.String(255))
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_id', name='uq_progress_student_course'),
    )

    def __repr__(self):
        return f'<Progress student={self.student_id} course={self.course_id} {self.completion_percentage}%>'


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    link = db.Column(db.String(255))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notification to={self.user_id} read={self.is_read}>'


def notify(user_id, message, link=None):
    """Helper to create + persist a notification. Caller must commit or this
    commits its own lightweight transaction."""
    n = Notification(user_id=user_id, message=message, link=link)
    db.session.add(n)
    return n
