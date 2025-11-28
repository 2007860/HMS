from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from models import db, User, Doctor, Patient, Department, Appointment, Treatment
from utils.decorators import admin_required
from utils.validators import validate_required_field, sanitize_input
from datetime import datetime
from sqlalchemy import or_

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with statistics"""
    total_doctors = Doctor.query.filter_by(is_available=True).count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    pending_appointments = Appointment.query.filter_by(status='booked').count()
    
    # Recent appointments
    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments,
                         pending_appointments=pending_appointments,
                         recent_appointments=recent_appointments)


@admin_bp.route('/departments')
@login_required
@admin_required
def departments():
    """List all departments"""
    departments = Department.query.all()
    return render_template('admin/departments.html', departments=departments)


@admin_bp.route('/departments/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_department():
    """Add new department"""
    if request.method == 'POST':
        name = sanitize_input(request.form.get('name'))
        description = sanitize_input(request.form.get('description'))
        
        # Validation
        is_valid, error_msg = validate_required_field(name, 'Department name')
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('admin.add_department'))
        
        if Department.query.filter_by(name=name).first():
            flash('Department already exists.', 'danger')
            return redirect(url_for('admin.add_department'))
        
        department = Department(name=name, description=description)
        db.session.add(department)
        db.session.commit()
        
        flash('Department added successfully!', 'success')
        return redirect(url_for('admin.departments'))
    
    return render_template('admin/department_form.html', department=None)


@admin_bp.route('/doctors')
@login_required
@admin_required
def doctors():
    """List all doctors"""
    search_query = request.args.get('search', '')
    
    if search_query:
        doctors = Doctor.query.join(User).join(Department).filter(
            or_(
                User.username.ilike(f'%{search_query}%'),
                Doctor.specialization.ilike(f'%{search_query}%'),
                Department.name.ilike(f'%{search_query}%')
            )
        ).all()
    else:
        doctors = Doctor.query.all()
    
    return render_template('admin/doctors.html', doctors=doctors, search_query=search_query)


@admin_bp.route('/doctors/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_doctor():
    """Add new doctor"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        department_id = request.form.get('department_id')
        specialization = request.form.get('specialization')
        qualification = request.form.get('qualification')
        experience_years = request.form.get('experience_years', 0)
        contact = request.form.get('contact')
        
        # Check if username or email exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('admin.add_doctor'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('admin.add_doctor'))
        
        # Create user
        user = User(username=username, email=email, role='doctor')
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        # Create doctor profile
        doctor = Doctor(
            user_id=user.id,
            department_id=department_id,
            specialization=specialization,
            qualification=qualification,
            experience_years=int(experience_years),
            contact=contact
        )
        db.session.add(doctor)
        db.session.commit()
        
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('admin.doctors'))
    
    departments = Department.query.all()
    return render_template('admin/doctor_form.html', departments=departments, doctor=None)


@admin_bp.route('/doctors/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_doctor(id):
    """Edit doctor profile"""
    doctor = Doctor.query.get_or_404(id)
    
    if request.method == 'POST':
        doctor.user.username = request.form.get('username')
        doctor.user.email = request.form.get('email')
        doctor.department_id = request.form.get('department_id')
        doctor.specialization = request.form.get('specialization')
        doctor.qualification = request.form.get('qualification')
        doctor.experience_years = int(request.form.get('experience_years', 0))
        doctor.contact = request.form.get('contact')
        
        # Update password if provided
        new_password = request.form.get('password')
        if new_password:
            doctor.user.set_password(new_password)
        
        db.session.commit()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('admin.doctors'))
    
    departments = Department.query.all()
    return render_template('admin/doctor_form.html', departments=departments, doctor=doctor)


@admin_bp.route('/doctors/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_doctor(id):
    """Delete/deactivate doctor"""
    doctor = Doctor.query.get_or_404(id)
    doctor.user.is_active = False
    db.session.commit()
    flash('Doctor has been deactivated.', 'success')
    return redirect(url_for('admin.doctors'))


@admin_bp.route('/doctors/blacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def blacklist_doctor(id):
    """Blacklist doctor"""
    doctor = Doctor.query.get_or_404(id)
    doctor.user.is_blacklisted = True
    doctor.user.is_active = False
    db.session.commit()
    flash('Doctor has been blacklisted.', 'warning')
    return redirect(url_for('admin.doctors'))


@admin_bp.route('/doctors/unblacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def unblacklist_doctor(id):
    """Unblacklist doctor"""
    doctor = Doctor.query.get_or_404(id)
    doctor.user.is_blacklisted = False
    doctor.user.is_active = True
    db.session.commit()
    flash('Doctor has been removed from blacklist.', 'success')
    return redirect(url_for('admin.doctors'))


@admin_bp.route('/patients')
@login_required
@admin_required
def patients():
    """List all patients"""
    search_query = request.args.get('search', '')
    
    if search_query:
        patients = Patient.query.join(User).filter(
            or_(
                User.username.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%'),
                Patient.contact.ilike(f'%{search_query}%')
            )
        ).all()
    else:
        patients = Patient.query.all()
    
    return render_template('admin/patients.html', patients=patients, search_query=search_query)


@admin_bp.route('/patients/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_patient(id):
    """Edit patient information"""
    patient = Patient.query.get_or_404(id)
    
    if request.method == 'POST':
        patient.user.username = request.form.get('username')
        patient.user.email = request.form.get('email')
        
        dob_str = request.form.get('dob')
        if dob_str:
            patient.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
        
        patient.gender = request.form.get('gender')
        patient.contact = request.form.get('contact')
        patient.address = request.form.get('address')
        patient.blood_group = request.form.get('blood_group')
        
        db.session.commit()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('admin.patients'))
    
    return render_template('admin/patient_form.html', patient=patient)


@admin_bp.route('/patients/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_patient(id):
    """Delete/deactivate patient"""
    patient = Patient.query.get_or_404(id)
    patient.user.is_active = False
    db.session.commit()
    flash('Patient has been deactivated.', 'success')
    return redirect(url_for('admin.patients'))


@admin_bp.route('/patients/blacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def blacklist_patient(id):
    """Blacklist patient"""
    patient = Patient.query.get_or_404(id)
    patient.user.is_blacklisted = True
    patient.user.is_active = False
    db.session.commit()
    flash('Patient has been blacklisted.', 'warning')
    return redirect(url_for('admin.patients'))


@admin_bp.route('/patients/unblacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def unblacklist_patient(id):
    """Unblacklist patient"""
    patient = Patient.query.get_or_404(id)
    patient.user.is_blacklisted = False
    patient.user.is_active = True
    db.session.commit()
    flash('Patient has been removed from blacklist.', 'success')
    return redirect(url_for('admin.patients'))


@admin_bp.route('/departments/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_department(id):
    """Edit department"""
    department = Department.query.get_or_404(id)
    
    if request.method == 'POST':
        name = sanitize_input(request.form.get('name'))
        description = sanitize_input(request.form.get('description'))
        
        # Validation
        is_valid, error_msg = validate_required_field(name, 'Department name')
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('admin.edit_department', id=id))
        
        # Check if name already exists (excluding current department)
        existing = Department.query.filter_by(name=name).first()
        if existing and existing.id != id:
            flash('Department name already exists.', 'danger')
            return redirect(url_for('admin.edit_department', id=id))
        
        department.name = name
        department.description = description
        db.session.commit()
        
        flash('Department updated successfully!', 'success')
        return redirect(url_for('admin.departments'))
    
    return render_template('admin/department_form.html', department=department)


@admin_bp.route('/departments/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_department(id):
    """Delete department"""
    department = Department.query.get_or_404(id)
    
    # Check if department has doctors
    if department.doctors:
        flash('Cannot delete department with assigned doctors.', 'danger')
        return redirect(url_for('admin.departments'))
    
    db.session.delete(department)
    db.session.commit()
    flash('Department deleted successfully!', 'success')
    return redirect(url_for('admin.departments'))


@admin_bp.route('/appointments')
@login_required
@admin_required
def appointments():
    """View all appointments"""
    status_filter = request.args.get('status', '')
    
    if status_filter:
        appointments = Appointment.query.filter_by(status=status_filter).order_by(Appointment.appointment_date.desc()).all()
    else:
        appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('admin/appointments.html', appointments=appointments, status_filter=status_filter)
