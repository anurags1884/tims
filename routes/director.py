from datetime import datetime, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import (User, Trainer, Student, Course, Enrollment, CourseRequest,
                     Attendance, LeaveRequest, Progress, notify)
from forms import CourseForm, TrainerForm
from utils import role_required, csv_response

director_bp = Blueprint('director', __name__, url_prefix='/director')


@director_bp.before_request
@login_required
@role_required('director')
def guard():
    """Applies auth + role check to every route in this blueprint."""
    pass


# ---------------------------------------------------------------- DASHBOARD
@director_bp.route('/dashboard')
def dashboard():
    total_students = Student.query.count()
    total_trainers = Trainer.query.count()
    total_courses = Course.query.count()
    pending_trainer_approvals = User.query.filter_by(role='trainer', is_approved=False).count()
    pending_course_requests = CourseRequest.query.filter_by(status='pending').count()
    pending_leave_requests = LeaveRequest.query.filter_by(status='pending').count()
    pending_approvals = pending_trainer_approvals + pending_course_requests + pending_leave_requests

    # Student growth over the last 6 months
    months, student_growth = [], []
    today = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    for i in range(5, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        month_start = datetime(y, m, 1)
        month_end = datetime(y + 1, 1, 1) if m == 12 else datetime(y, m + 1, 1)
        count = Student.query.join(User).filter(
            User.created_at >= month_start, User.created_at < month_end
        ).count()
        months.append(month_start.strftime('%b %Y'))
        student_growth.append(count)

    # Course enrollment distribution (top 6 courses)
    course_rows = (db.session.query(Course.name, func.count(Enrollment.id))
                   .join(Enrollment, Enrollment.course_id == Course.id)
                   .filter(Enrollment.status == 'active')
                   .group_by(Course.id).order_by(func.count(Enrollment.id).desc()).limit(6).all())
    course_labels = [r[0] for r in course_rows] or ['No enrollments yet']
    course_counts = [r[1] for r in course_rows] or [0]

    recent_students = (Student.query.join(User).order_by(User.created_at.desc()).limit(5).all())

    return render_template(
        'director/dashboard.html',
        total_students=total_students,
        total_trainers=total_trainers,
        total_courses=total_courses,
        pending_approvals=pending_approvals,
        months=months, student_growth=student_growth,
        course_labels=course_labels, course_counts=course_counts,
        recent_students=recent_students,
    )


# ---------------------------------------------------------------- TRAINERS
@director_bp.route('/trainers')
def trainers():
    search = request.args.get('q', '').strip()
    query = Trainer.query.join(User)
    if search:
        like = f'%{search}%'
        query = query.filter(db.or_(User.name.ilike(like), User.email.ilike(like)))
    all_trainers = query.order_by(User.name).all()
    return render_template('director/trainers.html', trainers=all_trainers, search=search)


@director_bp.route('/trainers/add', methods=['GET', 'POST'])
def add_trainer():
    form = TrainerForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash('A user with that email already exists.', 'danger')
        else:
            user = User(name=form.name.data, email=email, phone=form.phone.data,
                        role='trainer', is_approved=True)
            user.set_password(form.password.data or 'trainer123')
            db.session.add(user)
            db.session.flush()
            db.session.add(Trainer(
                user_id=user.id, specialization=form.specialization.data,
                qualification=form.qualification.data,
                experience_years=form.experience_years.data or 0))
            db.session.commit()
            notify(user.id, 'Welcome! Your trainer account was created by the Director.')
            flash('Trainer added successfully.', 'success')
            return redirect(url_for('director.trainers'))
    return render_template('director/trainer_form.html', form=form, mode='add')


@director_bp.route('/trainers/<int:trainer_id>/edit', methods=['GET', 'POST'])
def edit_trainer(trainer_id):
    trainer = Trainer.query.get_or_404(trainer_id)
    user = trainer.user
    form = TrainerForm(obj=user)
    if request.method == 'GET':
        form.specialization.data = trainer.specialization
        form.qualification.data = trainer.qualification
        form.experience_years.data = trainer.experience_years
        form.is_approved.data = user.is_approved
        form.password.data = ''

    if form.validate_on_submit():
        user.name = form.name.data
        user.phone = form.phone.data
        was_approved = user.is_approved
        user.is_approved = form.is_approved.data
        if form.password.data:
            user.set_password(form.password.data)
        trainer.specialization = form.specialization.data
        trainer.qualification = form.qualification.data
        trainer.experience_years = form.experience_years.data or 0
        db.session.commit()
        if not was_approved and user.is_approved:
            notify(user.id, 'Your trainer account has been approved by the Director!')
        flash('Trainer updated successfully.', 'success')
        return redirect(url_for('director.trainers'))
    return render_template('director/trainer_form.html', form=form, mode='edit', trainer=trainer)


@director_bp.route('/trainers/<int:trainer_id>/delete', methods=['POST'])
def delete_trainer(trainer_id):
    trainer = Trainer.query.get_or_404(trainer_id)
    user = trainer.user
    Course.query.filter_by(trainer_id=trainer.id).update({'trainer_id': None})
    db.session.delete(user)
    db.session.commit()
    flash('Trainer removed.', 'info')
    return redirect(url_for('director.trainers'))


@director_bp.route('/trainers/<int:trainer_id>/approve', methods=['POST'])
def approve_trainer(trainer_id):
    trainer = Trainer.query.get_or_404(trainer_id)
    trainer.user.is_approved = True
    db.session.commit()
    notify(trainer.user.id, 'Your trainer account has been approved by the Director!')
    flash(f'{trainer.user.name} approved.', 'success')
    return redirect(request.referrer or url_for('director.approvals'))


# ---------------------------------------------------------------- STUDENTS
@director_bp.route('/students')
def students():
    search = request.args.get('q', '').strip()
    query = Student.query.join(User)
    if search:
        like = f'%{search}%'
        query = query.filter(db.or_(User.name.ilike(like), User.email.ilike(like)))
    all_students = query.order_by(User.name).all()
    return render_template('director/students.html', students=all_students, search=search)


@director_bp.route('/students/<int:student_id>')
def student_profile(student_id):
    student = Student.query.get_or_404(student_id)
    enrollments = student.enrollments.all()
    progress_records = {p.course_id: p for p in student.progress_records.all()}
    attendance_summary = {}
    for e in enrollments:
        total = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id).count()
        present = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id, status='present').count()
        attendance_summary[e.course_id] = round((present / total) * 100, 1) if total else 0
    return render_template('director/student_profile.html', student=student, enrollments=enrollments,
                            progress_records=progress_records, attendance_summary=attendance_summary)


@director_bp.route('/students/<int:student_id>/toggle-active', methods=['POST'])
def toggle_student_active(student_id):
    student = Student.query.get_or_404(student_id)
    student.user.is_active_account = not student.user.is_active_account
    db.session.commit()
    state = 'activated' if student.user.is_active_account else 'deactivated'
    flash(f'Student account {state}.', 'info')
    return redirect(url_for('director.students'))


@director_bp.route('/students/export.csv')
def export_students():
    rows = []
    for s in Student.query.join(User).order_by(User.name).all():
        rows.append([s.user.name, s.user.email, s.user.phone or '', s.enrollments.count(),
                     s.enrollment_date.strftime('%Y-%m-%d') if s.enrollment_date else ''])
    return csv_response('students.csv', ['Name', 'Email', 'Phone', 'Enrollments', 'Joined'], rows)


# ---------------------------------------------------------------- COURSES
@director_bp.route('/courses')
def courses():
    search = request.args.get('q', '').strip()
    query = Course.query
    if search:
        query = query.filter(Course.name.ilike(f'%{search}%'))
    all_courses = query.order_by(Course.created_at.desc()).all()
    return render_template('director/courses.html', courses=all_courses, search=search)


def _trainer_choices():
    return [(0, '-- Unassigned --')] + [
        (t.id, t.user.name) for t in Trainer.query.join(User).filter(User.is_approved == True).order_by(User.name)
    ]


@director_bp.route('/courses/add', methods=['GET', 'POST'])
def add_course():
    form = CourseForm()
    form.trainer_id.choices = _trainer_choices()
    if form.validate_on_submit():
        course = Course(
            name=form.name.data, description=form.description.data,
            duration_weeks=form.duration_weeks.data, fee=form.fee.data,
            capacity=form.capacity.data, is_active=form.is_active.data,
            trainer_id=form.trainer_id.data or None, created_by=current_user.id,
        )
        db.session.add(course)
        db.session.commit()
        if course.trainer_id:
            notify(course.trainer.user.id, f'You were assigned to a new course: {course.name}')
        flash('Course created successfully.', 'success')
        return redirect(url_for('director.courses'))
    return render_template('director/course_form.html', form=form, mode='add')


@director_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    form = CourseForm(obj=course)
    form.trainer_id.choices = _trainer_choices()
    if request.method == 'GET':
        form.trainer_id.data = course.trainer_id or 0

    if form.validate_on_submit():
        old_trainer_id = course.trainer_id
        course.name = form.name.data
        course.description = form.description.data
        course.duration_weeks = form.duration_weeks.data
        course.fee = form.fee.data
        course.capacity = form.capacity.data
        course.is_active = form.is_active.data
        course.trainer_id = form.trainer_id.data or None
        db.session.commit()
        if course.trainer_id and course.trainer_id != old_trainer_id:
            notify(course.trainer.user.id, f'You were assigned to course: {course.name}')
        flash('Course updated successfully.', 'success')
        return redirect(url_for('director.courses'))
    return render_template('director/course_form.html', form=form, mode='edit', course=course)


@director_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'info')
    return redirect(url_for('director.courses'))


@director_bp.route('/courses/export.csv')
def export_courses():
    rows = []
    for c in Course.query.order_by(Course.name).all():
        rows.append([c.name, c.trainer.user.name if c.trainer else 'Unassigned',
                     c.duration_weeks, str(c.fee), c.enrolled_count, c.capacity,
                     'Active' if c.is_active else 'Inactive'])
    return csv_response('courses.csv',
                         ['Course', 'Trainer', 'Duration (wk)', 'Fee', 'Enrolled', 'Capacity', 'Status'], rows)


# ---------------------------------------------------------------- APPROVALS
@director_bp.route('/approvals')
def approvals():
    pending_trainers = Trainer.query.join(User).filter(User.is_approved == False).all()
    pending_leaves = (LeaveRequest.query.filter_by(requester_role='trainer', status='pending')
                       .order_by(LeaveRequest.created_at.desc()).all())
    return render_template('director/approvals.html', pending_trainers=pending_trainers,
                            pending_leaves=pending_leaves)


@director_bp.route('/leave/<int:leave_id>/<string:decision>', methods=['POST'])
def decide_trainer_leave(leave_id, decision):
    leave = LeaveRequest.query.get_or_404(leave_id)
    if decision not in ('approved', 'rejected'):
        flash('Invalid decision.', 'danger')
        return redirect(url_for('director.approvals'))
    leave.status = decision
    leave.approver_id = current_user.id
    leave.responded_at = datetime.utcnow()
    db.session.commit()
    notify(leave.requester_id, f'Your leave request ({leave.from_date} to {leave.to_date}) was {decision}.')
    flash(f'Leave request {decision}.', 'success')
    return redirect(url_for('director.approvals'))


# ---------------------------------------------------------------- REPORTS
@director_bp.route('/reports')
def reports():
    # Simple aggregate report data
    course_performance = []
    for c in Course.query.all():
        avg_marks = db.session.query(func.avg(Progress.marks)).filter(Progress.course_id == c.id).scalar()
        course_performance.append({
            'course': c.name,
            'enrolled': c.enrolled_count,
            'avg_marks': round(float(avg_marks), 1) if avg_marks else 0,
        })
    return render_template('director/reports.html', course_performance=course_performance)
