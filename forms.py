from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SelectField, TextAreaField, DecimalField,
    IntegerField, DateField, BooleanField, SubmitField
)
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember me')
    submit = SubmitField('Log In')


class RegisterForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=150)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    role = SelectField('Register as', choices=[('student', 'Student'), ('trainer', 'Trainer')],
                        validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password',
                                      validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    # Trainer-only optional fields
    specialization = StringField('Specialization', validators=[Optional(), Length(max=150)])
    qualification = StringField('Qualification', validators=[Optional(), Length(max=150)])
    experience_years = IntegerField('Years of Experience', validators=[Optional(), NumberRange(min=0, max=60)])
    submit = SubmitField('Create Account')


class ForgotPasswordForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Send Reset Link')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password',
                                      validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Reset Password')


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password',
                                      validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Update Password')


class ProfileForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    specialization = StringField('Specialization', validators=[Optional(), Length(max=150)])
    qualification = StringField('Qualification', validators=[Optional(), Length(max=150)])
    bio = TextAreaField('Bio', validators=[Optional(), Length(max=1000)])
    experience_years = IntegerField('Years of Experience', validators=[Optional(), NumberRange(min=0, max=60)])
    guardian_name = StringField('Guardian Name', validators=[Optional(), Length(max=120)])
    address = TextAreaField('Address', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Save Changes')


class CourseForm(FlaskForm):
    name = StringField('Course Name', validators=[DataRequired(), Length(min=2, max=150)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=2000)])
    duration_weeks = IntegerField('Duration (weeks)', validators=[DataRequired(), NumberRange(min=1, max=104)])
    fee = DecimalField('Fee', validators=[DataRequired(), NumberRange(min=0)])
    capacity = IntegerField('Capacity', validators=[DataRequired(), NumberRange(min=1, max=1000)])
    trainer_id = SelectField('Assign Trainer', coerce=int, validators=[Optional()])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Course')


class TrainerForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=150)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    password = PasswordField('Password', validators=[Optional(), Length(min=6)])
    specialization = StringField('Specialization', validators=[Optional(), Length(max=150)])
    qualification = StringField('Qualification', validators=[Optional(), Length(max=150)])
    experience_years = IntegerField('Years of Experience', validators=[Optional(), NumberRange(min=0, max=60)])
    is_approved = BooleanField('Approved')
    submit = SubmitField('Save Trainer')


class LeaveRequestForm(FlaskForm):
    reason = StringField('Reason', validators=[DataRequired(), Length(min=3, max=255)])
    from_date = DateField('From Date', validators=[DataRequired()])
    to_date = DateField('To Date', validators=[DataRequired()])
    submit = SubmitField('Submit Request')


class AttendanceForm(FlaskForm):
    course_id = SelectField('Course', coerce=int, validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    submit = SubmitField('Load Students')


class ProgressForm(FlaskForm):
    marks = DecimalField('Marks (out of 100)', validators=[DataRequired(), NumberRange(min=0, max=100)])
    completion_percentage = IntegerField('Completion %', validators=[DataRequired(), NumberRange(min=0, max=100)])
    remarks = StringField('Remarks', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Update Progress')
