from datetime import datetime
from extensions import db


class LeaveRequest(db.Model):
    """
    Unified leave-request table.
    Students -> approved by their course Trainer.
    Trainers  -> approved by the Director.
    """
    __tablename__ = 'leave_requests'

    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    requester_role = db.Column(db.Enum('trainer', 'student', name='leave_requester_role'), nullable=False)
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    reason = db.Column(db.String(255), nullable=False)
    from_date = db.Column(db.Date, nullable=False)
    to_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum('pending', 'approved', 'rejected', name='leave_status'), default='pending')
    remarks = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    responded_at = db.Column(db.DateTime)

    requester = db.relationship('User', foreign_keys=[requester_id], backref='leave_requests_made')
    approver = db.relationship('User', foreign_keys=[approver_id], backref='leave_requests_handled')

    def __repr__(self):
        return f'<LeaveRequest {self.requester_role}#{self.requester_id} {self.status}>'
