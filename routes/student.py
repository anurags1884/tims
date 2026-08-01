from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Course, Enrollment, CourseRequest, Attendance, Progress, User, notify
from forms import LeaveRequestForm
from utils import role_required

student_bp = Blueprint('student', __name__, url_prefix='/student')


@student_bp.before_request
@login_required
@role_required('student')
def guard():
    pass


def _me():
    return current_user.student_profile


# ---------------------------------------------------------------- DASHBOARD
@student_bp.route('/dashboard')
def dashboard():
    student = _me()
    enrollments = student.enrollments.filter_by(status='active').all()

    attendance_pct = {}
    for e in enrollments:
        total = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id).count()
        present = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id, status='present').count()
        attendance_pct[e.course_id] = round((present / total) * 100, 1) if total else 0

    overall_attendance = round(sum(attendance_pct.values()) / len(attendance_pct), 1) if attendance_pct else 0

    progress_records = {p.course_id: p for p in student.progress_records.all()}
    avg_completion = (round(sum(p.completion_percentage for p in progress_records.values()) / len(progress_records), 1)
                       if progress_records else 0)

    from models import Notification
    recent_notifications = (Notification.query.filter_by(user_id=current_user.id)
                             .order_by(Notification.created_at.desc()).limit(5).all())

    return render_template('student/dashboard.html', enrollments=enrollments, attendance_pct=attendance_pct,
                            overall_attendance=overall_attendance, progress_records=progress_records,
                            avg_completion=avg_completion, recent_notifications=recent_notifications)


# ---------------------------------------------------------------- COURSE REQUEST / BROWSE
@student_bp.route('/courses')
def browse_courses():
    student = _me()
    search = request.args.get('q', '').strip()
    query = Course.query.filter_by(is_active=True)
    if search:
        query = query.filter(Course.name.ilike(f'%{search}%'))
    all_courses = query.order_by(Course.name).all()

    enrolled_ids = {e.course_id for e in student.enrollments.all()}
    pending_ids = {r.course_id for r in student.course_requests.filter_by(status='pending').all()}

    return render_template('student/courses.html', courses=all_courses, search=search,
                            enrolled_ids=enrolled_ids, pending_ids=pending_ids)


@student_bp.route('/courses/<int:course_id>/request', methods=['POST'])
def request_course(course_id):
    student = _me()
    course = Course.query.get_or_404(course_id)

    already_enrolled = Enrollment.query.filter_by(student_id=student.id, course_id=course_id).first()
    already_pending = CourseRequest.query.filter_by(student_id=student.id, course_id=course_id,
                                                      status='pending').first()
    if already_enrolled:
        flash('You are already enrolled in this course.', 'info')
    elif already_pending:
        flash('You already have a pending request for this course.', 'info')
    elif course.seats_left <= 0:
        flash('This course is currently full.', 'warning')
    else:
        db.session.add(CourseRequest(student_id=student.id, course_id=course_id))
        db.session.commit()
        if course.trainer:
            notify(course.trainer.user_id, f'{current_user.name} requested to join "{course.name}".',
                   link=url_for('trainer.requests_list'))
        flash('Enrollment request sent!', 'success')

    return redirect(url_for('student.browse_courses'))


@student_bp.route('/my-courses')
def my_courses():
    student = _me()
    enrollments = student.enrollments.all()
    progress_records = {p.course_id: p for p in student.progress_records.all()}
    return render_template('student/my_courses.html', enrollments=enrollments, progress_records=progress_records)


# ---------------------------------------------------------------- LEAVE REQUEST
@student_bp.route('/leave', methods=['GET', 'POST'])
def leave():
    form = LeaveRequestForm()
    if form.validate_on_submit():
        from models import LeaveRequest
        lr = LeaveRequest(requester_id=current_user.id, requester_role='student',
                           reason=form.reason.data, from_date=form.from_date.data, to_date=form.to_date.data)
        db.session.add(lr)
        db.session.commit()

        # Notify trainers of this student's active courses
        student = _me()
        trainer_ids = {e.course.trainer.user_id for e in student.enrollments.all() if e.course.trainer}
        for uid in trainer_ids:
            notify(uid, f'{current_user.name} (Student) requested leave.', link=url_for('trainer.leave'))

        flash('Leave request submitted.', 'success')
        return redirect(url_for('student.leave'))

    from models import LeaveRequest
    my_leaves = (LeaveRequest.query.filter_by(requester_id=current_user.id)
                 .order_by(LeaveRequest.created_at.desc()).all())
    return render_template('student/leave.html', form=form, my_leaves=my_leaves)


# ---------------------------------------------------------------- PROGRESS
@student_bp.route('/progress')
def progress():
    student = _me()
    enrollments = student.enrollments.all()
    progress_records = {p.course_id: p for p in student.progress_records.all()}
    attendance_pct = {}
    for e in enrollments:
        total = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id).count()
        present = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id, status='present').count()
        attendance_pct[e.course_id] = round((present / total) * 100, 1) if total else 0
    return render_template('student/progress.html', enrollments=enrollments, progress_records=progress_records,
                            attendance_pct=attendance_pct)
