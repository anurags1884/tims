from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Notification
from forms import ProfileForm, ChangePasswordForm

common_bp = Blueprint('common', __name__)


@common_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(obj=current_user)

    if request.method == 'GET':
        if current_user.role == 'trainer' and current_user.trainer_profile:
            form.specialization.data = current_user.trainer_profile.specialization
            form.qualification.data = current_user.trainer_profile.qualification
            form.bio.data = current_user.trainer_profile.bio
            form.experience_years.data = current_user.trainer_profile.experience_years
        if current_user.role == 'student' and current_user.student_profile:
            form.guardian_name.data = current_user.student_profile.guardian_name
            form.address.data = current_user.student_profile.address

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.phone = form.phone.data

        if current_user.role == 'trainer' and current_user.trainer_profile:
            current_user.trainer_profile.specialization = form.specialization.data
            current_user.trainer_profile.qualification = form.qualification.data
            current_user.trainer_profile.bio = form.bio.data
            current_user.trainer_profile.experience_years = form.experience_years.data or 0

        if current_user.role == 'student' and current_user.student_profile:
            current_user.student_profile.guardian_name = form.guardian_name.data
            current_user.student_profile.address = form.address.data

        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('common.profile'))

    return render_template('profile.html', form=form)


@common_bp.route('/profile/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('Current password is incorrect.', 'danger')
        else:
            current_user.set_password(form.password.data)
            db.session.commit()
            flash('Password changed successfully.', 'success')
            return redirect(url_for('common.profile'))
    return render_template('change_password.html', form=form)


@common_bp.route('/notifications')
@login_required
def notifications():
    page = request.args.get('page', 1, type=int)
    pagination = (Notification.query.filter_by(user_id=current_user.id)
                  .order_by(Notification.created_at.desc())
                  .paginate(page=page, per_page=15, error_out=False))
    # Mark all as read once viewed
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return render_template('notifications.html', pagination=pagination)


@common_bp.route('/notifications/<int:notif_id>/open')
@login_required
def open_notification(notif_id):
    n = Notification.query.filter_by(id=notif_id, user_id=current_user.id).first_or_404()
    n.is_read = True
    db.session.commit()
    return redirect(n.link or url_for('common.notifications'))
