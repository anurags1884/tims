# second change
# first line
import os
import click
from flask import Flask, render_template, redirect, url_for
from flask_login import current_user, login_required

from config import config_map
from extensions import db, login_manager, bcrypt


def create_app(config_name=None):
    config_name = config_name or os.environ.get('FLASK_ENV', 'development')
    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map['default']))

    # ---- init extensions ----
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    # ---- import models so SQLAlchemy metadata is registered ----
    with app.app_context():
        import models  # noqa: F401

    # ---- register blueprints ----
    from routes.auth import auth_bp
    from routes.director import director_bp
    from routes.trainer import trainer_bp
    from routes.student import student_bp
    from routes.common import common_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(director_bp)
    app.register_blueprint(trainer_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(common_bp)

    # ---- root route ----
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for(f'{current_user.role}.dashboard'))
        return redirect(url_for('auth.login'))

    # ---- context processor: unread notification count for navbar ----
    @app.context_processor
    def inject_notifications():
        if current_user.is_authenticated:
            from models import Notification
            unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            latest = (Notification.query.filter_by(user_id=current_user.id)
                      .order_by(Notification.created_at.desc()).limit(5).all())
            pending_approvals_count = 0
            if current_user.role == 'director':
                from models import User, CourseRequest, LeaveRequest
                pending_approvals_count = (
                    User.query.filter_by(role='trainer', is_approved=False).count()
                    + LeaveRequest.query.filter_by(requester_role='trainer', status='pending').count()
                )
            return dict(unread_count=unread, latest_notifications=latest,
                        pending_approvals_count=pending_approvals_count)
        return dict(unread_count=0, latest_notifications=[], pending_approvals_count=0)

    # ---- error handlers ----
    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('403.html'), 403

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template('500.html'), 500

    # ---- CLI commands ----
    @app.cli.command('init-db')
    def init_db():
        """Create all tables."""
        db.create_all()
        click.echo('Database tables created.')

    @app.cli.command('seed')
    def seed():
        """Seed the database with a default Director account and demo data."""
        from seed import run_seed
        run_seed()
        click.echo('Database seeded.')

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
