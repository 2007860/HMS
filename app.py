from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, current_user
from models import db, User, Department
from config import Config
from datetime import date
import logging
import os

# Import blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.doctor import doctor_bp
from routes.patient import patient_bp
from routes.api import api_bp

def create_app():
    """Application factory"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize database
    db.init_app(app)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(api_bp)
    
    # Home route
    @app.route('/')
    def home():
        """Home page - redirect based on login status"""
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'doctor':
                return redirect(url_for('doctor.dashboard'))
            elif current_user.role == 'patient':
                return redirect(url_for('patient.dashboard'))
        return redirect(url_for('auth.login'))
    
    # Template filters
    @app.template_filter('format_date')
    def format_date(value):
        """Format date for display"""
        if value is None:
            return ''
        if isinstance(value, date):
            return value.strftime('%B %d, %Y')
        return value
    
    @app.template_filter('format_time')
    def format_time(value):
        """Format time for display"""
        if value is None:
            return ''
        return value.strftime('%I:%M %p')
    
    # Initialize database tables and seed data
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create admin user if not exists
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@hospital.com',
                role='admin'
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
        
        # Create default departments if not exist
        default_departments = [
            {'name': 'Cardiology', 'description': 'Heart and cardiovascular diseases'},
            {'name': 'Neurology', 'description': 'Brain and nervous system disorders'},
            {'name': 'Orthopedics', 'description': 'Bone, joint, and muscle conditions'},
            {'name': 'Pediatrics', 'description': 'Medical care for children'},
            {'name': 'Dermatology', 'description': 'Skin, hair, and nail conditions'},
            {'name': 'General Medicine', 'description': 'General health consultations'}
        ]
        
        for dept_data in default_departments:
            if not Department.query.filter_by(name=dept_data['name']).first():
                dept = Department(**dept_data)
                db.session.add(dept)
        
        db.session.commit()
    
    return app


if __name__ == '__main__':
    # Suppress Flask's default logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    # Suppress Flask startup message
    cli = os.environ.get('FLASK_RUN_FROM_CLI')
    os.environ['FLASK_RUN_FROM_CLI'] = 'false'
    
    # Create app (database initialization happens inside create_app)
    app = create_app()
    
    # Only print the server port
    print('Server running at: http://127.0.0.1:5000')
    
    # Run development server without debug output
    app.run(debug=False, port=5000, use_reloader=False)

