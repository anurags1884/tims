import secrets
from datetime import datetime, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models import User, Trainer, Student, notify
from forms import LoginForm, RegisterForm, ForgotPasswordForm, ResetPasswordForm

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()

        if user and user.check_password(form.password.data):
            if user.role == 'trainer' and not user.is_approved:
                flash('Your trainer account is awaiting Director approval.', 'warning')
                return redirect(url_for('auth.login'))
            if not user.is_active_account:
                flash('Your account has been deactivated. Contact the Director.', 'danger')
                return redirect(url_for('auth.login'))

            login_user(user, remember=form.remember.data)
            flash(f'Welcome back, {user.name}!', 'success')
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for(f'{user.role}.dashboard'))

        flash('Invalid email or password.', 'danger')

    return render_template('auth/login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'danger')
            return render_template('auth/register.html', form=form)

        user = User(
            name=form.name.data.strip(),
            email=email,
            phone=form.phone.data,
            role=form.role.data,
        )
        user.set_password(form.password.data)

        # Trainers require Director approval; students are auto-approved.
        user.is_approved = (form.role.data == 'student')

        db.session.add(user)
        db.session.flush()  # get user.id before commit

        if form.role.data == 'student':
            db.session.add(Student(user_id=user.id))
        else:
            db.session.add(Trainer(
                user_id=user.id,
                specialization=form.specialization.data,
                qualification=form.qualification.data,
                experience_years=form.experience_years.data or 0,
            ))
            # Notify all directors of the new trainer registration awaiting approval.
            directors = User.query.filter_by(role='director').all()
            for d in directors:
                notify(d.id, f'New trainer registration: {user.name} needs approval.',
                       link=url_for('director.approvals'))

        db.session.commit()

        if form.role.data == 'trainer':
            flash('Account created! Please wait for Director approval before logging in.', 'info')
        else:
            flash('Account created successfully! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    reset_link = None
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
            db.session.commit()
            reset_link = url_for('auth.reset_password', token=token, _external=True)
            # NOTE: No SMTP server is configured in this local/XAMPP setup, so the
            # reset link is shown directly on screen instead of emailed.
            flash('Password reset link generated below (no mail server configured in this dev setup).', 'info')
        else:
            flash('If that email exists in our system, a reset link has been generated.', 'info')
    return render_template('auth/forgot_password.html', form=form, reset_link=reset_link)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expiry or user.reset_token_expiry < datetime.utcnow():
        flash('That reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.reset_token = None
        user.reset_token_expiry = None
        db.session.commit()
        flash('Password updated! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', form=form)
