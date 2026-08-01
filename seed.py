"""
Seed the database with a default Director account and a small set of demo
data so the app is immediately explorable after setup.

Run with:  flask seed
"""
from datetime import date, timedelta

from extensions import db
from models import User, Trainer, Student, Course, Enrollment, Progress, Attendance


def run_seed():
    # ---- Director ----
    if not User.query.filter_by(email='director@institute.com').first():
        director = User(name='Ananya Rao', email='director@institute.com', phone='9999900000',
                         role='director', is_approved=True)
        director.set_password('Director@123')
        db.session.add(director)

    # ---- Demo Trainer ----
    trainer_user = User.query.filter_by(email='trainer@institute.com').first()
    if not trainer_user:
        trainer_user = User(name='Rahul Mehta', email='trainer@institute.com', phone='9888800000',
                             role='trainer', is_approved=True)
        trainer_user.set_password('Trainer@123')
        db.session.add(trainer_user)
        db.session.flush()
        trainer_profile = Trainer(user_id=trainer_user.id, specialization='Full-Stack Web Development',
                                   qualification='M.Tech Computer Science', bio='8+ years teaching web technologies.',
                                   experience_years=8)
        db.session.add(trainer_profile)
    db.session.flush()

    trainer_profile = Trainer.query.filter_by(user_id=trainer_user.id).first()

    # ---- Demo Courses ----
    if not Course.query.filter_by(name='Python & Flask Bootcamp').first():
        c1 = Course(name='Python & Flask Bootcamp', description='Hands-on backend development with Flask & MySQL.',
                    duration_weeks=8, fee=299.00, capacity=30, trainer_id=trainer_profile.id, is_active=True)
        c2 = Course(name='Frontend with Bootstrap 5', description='Build responsive, modern UIs.',
                    duration_weeks=6, fee=199.00, capacity=25, trainer_id=trainer_profile.id, is_active=True)
        c3 = Course(name='Data Structures & Algorithms', description='Core CS fundamentals for interviews.',
                    duration_weeks=10, fee=349.00, capacity=40, trainer_id=None, is_active=True)
        db.session.add_all([c1, c2, c3])
    db.session.flush()

    # ---- Demo Students ----
    demo_students = [
        ('Priya Sharma', 'priya@student.com'),
        ('Rohan Verma', 'rohan@student.com'),
        ('Sneha Iyer', 'sneha@student.com'),
    ]
    course1 = Course.query.filter_by(name='Python & Flask Bootcamp').first()

    for name, email in demo_students:
        u = User.query.filter_by(email=email).first()
        if not u:
            u = User(name=name, email=email, phone='9000000000', role='student', is_approved=True)
            u.set_password('Student@123')
            db.session.add(u)
            db.session.flush()
            sp = Student(user_id=u.id)
            db.session.add(sp)
            db.session.flush()

            if course1:
                db.session.add(Enrollment(student_id=sp.id, course_id=course1.id, status='active'))
                db.session.add(Progress(student_id=sp.id, course_id=course1.id,
                                         marks=75, completion_percentage=60,
                                         remarks='Good progress so far.'))
                db.session.add(Attendance(student_id=sp.id, course_id=course1.id,
                                           date=date.today() - timedelta(days=1), status='present'))
                db.session.add(Attendance(student_id=sp.id, course_id=course1.id,
                                           date=date.today() - timedelta(days=2), status='present'))
                db.session.add(Attendance(student_id=sp.id, course_id=course1.id,
                                           date=date.today() - timedelta(days=3), status='absent'))

    db.session.commit()
    print('Seed complete. Login credentials:')
    print('  Director -> director@institute.com / Director@123')
    print('  Trainer  -> trainer@institute.com / Trainer@123')
    print('  Student  -> priya@student.com / Student@123')


if __name__ == '__main__':
    from app import create_app
    app = create_app()
    with app.app_context():
        db.create_all()
        run_seed()
