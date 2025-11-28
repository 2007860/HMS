from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required
from models import db, User, Patient
from utils.validators import validate_email, validate_password, validate_username, validate_phone, sanitize_input
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page for all user types"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            # Check if user is blacklisted
            if user.is_blacklisted:
                flash('Your account has been blacklisted. Please contact administration.', 'danger')
                return redirect(url_for('auth.login'))
            
            if not user.is_active:
                flash('Your account has been deactivated. Please contact admin.', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            
            # Redirect based on role
            if user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor.dashboard'))
            elif user.role == 'patient':
                return redirect(url_for('patient.dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Patient registration page"""
    if request.method == 'POST':
        username = sanitize_input(request.form.get('username'))
        email = sanitize_input(request.form.get('email'))
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Patient-specific fields
        dob_str = request.form.get('dob')
        gender = request.form.get('gender')
        contact = sanitize_input(request.form.get('contact'))
        address = sanitize_input(request.form.get('address'))
        blood_group = request.form.get('blood_group')
        
        # Enhanced validation
        is_valid, error_msg = validate_username(username)
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('auth.register'))
        
        is_valid, error_msg = validate_email(email)
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('auth.register'))
        
        is_valid, error_msg = validate_password(password)
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('auth.register'))
        
        is_valid, error_msg = validate_phone(contact)
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('auth.register'))
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))
        
        # Create user
        user = User(username=username, email=email, role='patient')
        user.set_password(password)
        db.session.add(user)
        db.session.flush()  # Get user.id
        
        # Create patient profile
        dob = datetime.strptime(dob_str, '%Y-%m-%d').date() if dob_str else None
        patient = Patient(
            user_id=user.id,
            date_of_birth=dob,
            gender=gender,
            contact=contact,
            address=address,
            blood_group=blood_group
        )
        db.session.add(patient)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Logout user"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
