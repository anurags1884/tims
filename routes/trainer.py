from datetime import datetime, date

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import (Course, Student, User, Enrollment, CourseRequest, Attendance,
                     LeaveRequest, Progress, notify)
from forms import CourseForm, LeaveRequestForm, ProgressForm
from utils import role_required

trainer_bp = Blueprint('trainer', __name__, url_prefix='/trainer')


@trainer_bp.before_request
@login_required
@role_required('trainer')
def guard():
    pass


def _my_trainer():
    return current_user.trainer_profile


# ---------------------------------------------------------------- DASHBOARD
@trainer_bp.route('/dashboard')
def dashboard():
    trainer = _my_trainer()
    my_courses = trainer.courses.all()
    course_ids = [c.id for c in my_courses]

    total_students = (db.session.query(func.count(func.distinct(Enrollment.student_id)))
                       .filter(Enrollment.course_id.in_(course_ids), Enrollment.status == 'active').scalar()
                       if course_ids else 0)

    pending_requests = (CourseRequest.query.filter(CourseRequest.course_id.in_(course_ids),
                                                     CourseRequest.status == 'pending').count()
                         if course_ids else 0)
    pending_leaves = LeaveRequest.query.filter_by(
        requester_role='student', status='pending'
    ).join(User, User.id == LeaveRequest.requester_id).join(
        Student, Student.user_id == User.id
    ).join(Enrollment, Enrollment.student_id == Student.id).filter(
        Enrollment.course_id.in_(course_ids)
    ).distinct().count() if course_ids else 0

    students_per_course = [(c.name, c.enrolled_count) for c in my_courses]

    # Average performance per course
    perf = []
    for c in my_courses:
        avg = db.session.query(func.avg(Progress.completion_percentage)).filter(Progress.course_id == c.id).scalar()
        perf.append((c.name, round(float(avg), 1) if avg else 0))

    return render_template('trainer/dashboard.html', my_courses=my_courses, total_students=total_students,
                            pending_requests=pending_requests, pending_leaves=pending_leaves,
                            students_per_course=students_per_course, perf=perf)


# ---------------------------------------------------------------- COURSES
@trainer_bp.route('/courses')
def courses():
    trainer = _my_trainer()
    return render_template('trainer/courses.html', courses=trainer.courses.all())


@trainer_bp.route('/courses/add', methods=['GET', 'POST'])
def add_course():
    form = CourseForm()
    form.trainer_id.choices = [(current_user.trainer_profile.id, current_user.name)]
    form.trainer_id.data = current_user.trainer_profile.id
    if form.validate_on_submit():
        course = Course(
            name=form.name.data, description=form.description.data,
            duration_weeks=form.duration_weeks.data, fee=form.fee.data,
            capacity=form.capacity.data, is_active=form.is_active.data,
            trainer_id=current_user.trainer_profile.id, created_by=current_user.id,
        )
        db.session.add(course)
        db.session.commit()
        flash('Course created successfully.', 'success')
        return redirect(url_for('trainer.courses'))
    return render_template('trainer/course_form.html', form=form, mode='add')


@trainer_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
def edit_course(course_id):
    course = Course.query.filter_by(id=course_id, trainer_id=current_user.trainer_profile.id).first_or_404()
    form = CourseForm(obj=course)
    form.trainer_id.choices = [(current_user.trainer_profile.id, current_user.name)]
    if request.method == 'GET':
        form.trainer_id.data = current_user.trainer_profile.id
    if form.validate_on_submit():
        course.name = form.name.data
        course.description = form.description.data
        course.duration_weeks = form.duration_weeks.data
        course.fee = form.fee.data
        course.capacity = form.capacity.data
        course.is_active = form.is_active.data
        db.session.commit()
        flash('Course updated.', 'success')
        return redirect(url_for('trainer.courses'))
    return render_template('trainer/course_form.html', form=form, mode='edit', course=course)


# ---------------------------------------------------------------- STUDENT REQUESTS
@trainer_bp.route('/requests')
def requests_list():
    trainer = _my_trainer()
    course_ids = [c.id for c in trainer.courses.all()]
    pending = (CourseRequest.query.filter(CourseRequest.course_id.in_(course_ids),
                                           CourseRequest.status == 'pending')
               .order_by(CourseRequest.requested_at.desc()).all() if course_ids else [])
    return render_template('trainer/requests.html', requests=pending)


@trainer_bp.route('/requests/<int:request_id>/<string:decision>', methods=['POST'])
def decide_request(request_id, decision):
    req = CourseRequest.query.get_or_404(request_id)
    if req.course.trainer_id != current_user.trainer_profile.id:
        flash('Not authorized for that request.', 'danger')
        return redirect(url_for('trainer.requests_list'))
    if decision not in ('approved', 'rejected'):
        flash('Invalid decision.', 'danger')
        return redirect(url_for('trainer.requests_list'))

    req.status = decision
    req.responded_at = datetime.utcnow()
    req.responded_by = current_user.id

    if decision == 'approved':
        existing = Enrollment.query.filter_by(student_id=req.student_id, course_id=req.course_id).first()
        if not existing:
            db.session.add(Enrollment(student_id=req.student_id, course_id=req.course_id))
        db.session.add(Progress(student_id=req.student_id, course_id=req.course_id))

    db.session.commit()
    notify(req.student.user_id, f'Your request for "{req.course.name}" was {decision}.')
    flash(f'Request {decision}.', 'success')
    return redirect(url_for('trainer.requests_list'))


# ---------------------------------------------------------------- ATTENDANCE
@trainer_bp.route('/attendance', methods=['GET', 'POST'])
def attendance():
    trainer = _my_trainer()
    my_courses = trainer.courses.all()
    course_id = request.args.get('course_id', type=int) or (my_courses[0].id if my_courses else None)
    selected_date_str = request.args.get('date') or date.today().isoformat()

    def parse_date(value):
        try:
            return datetime.strptime(value, '%Y-%m-%d').date()
        except (TypeError, ValueError):
            return date.today()

    students = []
    existing = {}
    if course_id:
        course = Course.query.get_or_404(course_id)
        enrollments = Enrollment.query.filter_by(course_id=course_id, status='active').all()
        students = [e.student for e in enrollments]
        recs = Attendance.query.filter_by(course_id=course_id, date=parse_date(selected_date_str)).all()
        existing = {r.student_id: r.status for r in recs}

    if request.method == 'POST':
        course_id = request.form.get('course_id', type=int)
        selected_date_str = request.form.get('date')
        attendance_date = parse_date(selected_date_str)
        enrollments = Enrollment.query.filter_by(course_id=course_id, status='active').all()
        for e in enrollments:
            status = request.form.get(f'status_{e.student_id}')
            if not status:
                continue
            rec = Attendance.query.filter_by(student_id=e.student_id, course_id=course_id,
                                              date=attendance_date).first()
            if rec:
                rec.status = status
            else:
                db.session.add(Attendance(student_id=e.student_id, course_id=course_id,
                                           date=attendance_date, status=status, marked_by=current_user.id))
        db.session.commit()
        flash('Attendance saved.', 'success')
        return redirect(url_for('trainer.attendance', course_id=course_id, date=selected_date_str))

    return render_template('trainer/attendance.html', my_courses=my_courses, course_id=course_id,
                            selected_date=selected_date_str, students=students, existing=existing)


@trainer_bp.route('/attendance/history')
def attendance_history():
    trainer = _my_trainer()
    my_courses = trainer.courses.all()
    course_id = request.args.get('course_id', type=int) or (my_courses[0].id if my_courses else None)
    records = []
    if course_id:
        records = (Attendance.query.filter_by(course_id=course_id)
                   .order_by(Attendance.date.desc()).limit(200).all())
    return render_template('trainer/attendance_history.html', my_courses=my_courses,
                            course_id=course_id, records=records)


# ---------------------------------------------------------------- LEAVE MANAGEMENT
@trainer_bp.route('/leave', methods=['GET', 'POST'])
def leave():
    form = LeaveRequestForm()
    if form.validate_on_submit():
        lr = LeaveRequest(requester_id=current_user.id, requester_role='trainer',
                           reason=form.reason.data, from_date=form.from_date.data, to_date=form.to_date.data)
        db.session.add(lr)
        db.session.commit()
        directors = User.query.filter_by(role='director').all()
        for d in directors:
            notify(d.id, f'{current_user.name} (Trainer) requested leave.', link=url_for('director.approvals'))
        flash('Leave request submitted to the Director.', 'success')
        return redirect(url_for('trainer.leave'))

    my_leaves = (LeaveRequest.query.filter_by(requester_id=current_user.id)
                 .order_by(LeaveRequest.created_at.desc()).all())

    trainer = _my_trainer()
    course_ids = [c.id for c in trainer.courses.all()]
    student_leaves = (LeaveRequest.query.filter_by(requester_role='student', status='pending')
                       .join(User, User.id == LeaveRequest.requester_id)
                       .join(Student, Student.user_id == User.id)
                       .join(Enrollment, Enrollment.student_id == Student.id)
                       .filter(Enrollment.course_id.in_(course_ids))
                       .distinct().order_by(LeaveRequest.created_at.desc()).all()) if course_ids else []

    return render_template('trainer/leave.html', form=form, my_leaves=my_leaves, student_leaves=student_leaves)


@trainer_bp.route('/leave/student/<int:leave_id>/<string:decision>', methods=['POST'])
def decide_student_leave(leave_id, decision):
    lr = LeaveRequest.query.get_or_404(leave_id)
    if decision not in ('approved', 'rejected'):
        flash('Invalid decision.', 'danger')
        return redirect(url_for('trainer.leave'))
    lr.status = decision
    lr.approver_id = current_user.id
    lr.responded_at = datetime.utcnow()
    db.session.commit()
    notify(lr.requester_id, f'Your leave request ({lr.from_date} to {lr.to_date}) was {decision}.')
    flash(f'Leave request {decision}.', 'success')
    return redirect(url_for('trainer.leave'))


# ---------------------------------------------------------------- STUDENT MONITORING
@trainer_bp.route('/students')
def students():
    trainer = _my_trainer()
    course_ids = [c.id for c in trainer.courses.all()]
    enrollments = Enrollment.query.filter(Enrollment.course_id.in_(course_ids)).all() if course_ids else []
    seen = {}
    for e in enrollments:
        seen[e.student_id] = e.student
    return render_template('trainer/students.html', students=list(seen.values()))


@trainer_bp.route('/students/<int:student_id>', methods=['GET', 'POST'])
def student_profile(student_id):
    student = Student.query.get_or_404(student_id)
    trainer = _my_trainer()
    course_ids = [c.id for c in trainer.courses.all()]
    enrollments = student.enrollments.filter(Enrollment.course_id.in_(course_ids)).all()

    form = ProgressForm()
    selected_course_id = request.args.get('course_id', type=int) or (enrollments[0].course_id if enrollments else None)

    if form.validate_on_submit():
        course_id = request.form.get('course_id', type=int)
        progress = Progress.query.filter_by(student_id=student.id, course_id=course_id).first()
        if not progress:
            progress = Progress(student_id=student.id, course_id=course_id)
            db.session.add(progress)
        progress.marks = form.marks.data
        progress.completion_percentage = form.completion_percentage.data
        progress.remarks = form.remarks.data
        progress.updated_by = current_user.id
        db.session.commit()
        notify(student.user_id, f'Your progress was updated for a course you are enrolled in.')
        flash('Progress updated.', 'success')
        return redirect(url_for('trainer.student_profile', student_id=student.id, course_id=course_id))

    attendance_summary = {}
    progress_records = {}
    for e in enrollments:
        total = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id).count()
        present = Attendance.query.filter_by(student_id=student.id, course_id=e.course_id, status='present').count()
        attendance_summary[e.course_id] = round((present / total) * 100, 1) if total else 0
        progress_records[e.course_id] = Progress.query.filter_by(student_id=student.id, course_id=e.course_id).first()

    if selected_course_id and progress_records.get(selected_course_id):
        p = progress_records[selected_course_id]
        form.marks.data = p.marks
        form.completion_percentage.data = p.completion_percentage
        form.remarks.data = p.remarks

    return render_template('trainer/student_profile.html', student=student, enrollments=enrollments,
                            attendance_summary=attendance_summary, progress_records=progress_records,
                            form=form, selected_course_id=selected_course_id)
