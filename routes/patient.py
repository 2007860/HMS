from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, Patient, Doctor, Department, Appointment, Treatment, DoctorAvailability, User
from utils.decorators import patient_required
from datetime import datetime, date, time, timedelta
from sqlalchemy import and_, or_

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

@patient_bp.route('/dashboard')
@login_required
@patient_required
def dashboard():
    """Patient dashboard"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    # All departments
    departments = Department.query.all()
    
    # Upcoming appointments
    today = date.today()
    upcoming_appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == patient.id,
            Appointment.appointment_date >= today,
            Appointment.status == 'booked'
        )
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).all()
    
    return render_template('patient/dashboard.html',
                         patient=patient,
                         departments=departments,
                         upcoming_appointments=upcoming_appointments)


@patient_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@patient_required
def profile():
    """View and edit patient profile"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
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
        
        # Update password if provided
        new_password = request.form.get('password')
        if new_password:
            patient.user.set_password(new_password)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('patient.profile'))
    
    return render_template('patient/profile.html', patient=patient)


@patient_bp.route('/doctors')
@login_required
@patient_required
def doctors():
    """List all doctors with availability"""
    search_query = request.args.get('search', '')
    department_filter = request.args.get('department', '')
    
    query = Doctor.query.filter_by(is_available=True)
    
    if search_query:
        query = query.join(User).join(Department).filter(
            or_(
                User.username.ilike(f'%{search_query}%'),
                Doctor.specialization.ilike(f'%{search_query}%'),
                Department.name.ilike(f'%{search_query}%')
            )
        )
    
    if department_filter:
        query = query.filter_by(department_id=department_filter)
    
    doctors = query.all()
    departments = Department.query.all()
    
    # Get availability for next 7 days for each doctor
    today = date.today()
    next_week = today + timedelta(days=7)
    
    doctor_availability = {}
    for doctor in doctors:
        slots = DoctorAvailability.query.filter(
            and_(
                DoctorAvailability.doctor_id == doctor.id,
                DoctorAvailability.available_date >= today,
                DoctorAvailability.available_date <= next_week,
                DoctorAvailability.is_booked == False
            )
        ).count()
        doctor_availability[doctor.id] = slots
    
    return render_template('patient/doctors.html',
                         doctors=doctors,
                         departments=departments,
                         doctor_availability=doctor_availability,
                         search_query=search_query,
                         department_filter=department_filter)


@patient_bp.route('/appointments/book', methods=['GET', 'POST'])
@login_required
@patient_required
def book_appointment():
    """Book an appointment"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        appointment_date_str = request.form.get('appointment_date')
        appointment_time_str = request.form.get('appointment_time')
        reason = request.form.get('reason')
        
        doctor = Doctor.query.get_or_404(doctor_id)
        appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        appointment_time = datetime.strptime(appointment_time_str, '%H:%M').time()
        
        # Check for conflicts
        existing_appointment = Appointment.query.filter(
            and_(
                Appointment.doctor_id == doctor_id,
                Appointment.appointment_date == appointment_date,
                Appointment.appointment_time == appointment_time,
                Appointment.status == 'booked'
            )
        ).first()
        
        if existing_appointment:
            flash('This time slot is already booked. Please choose another time.', 'danger')
            return redirect(url_for('patient.book_appointment'))
        
        # Create appointment
        appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            department_id=doctor.department_id,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            reason=reason,
            status='booked'
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('patient.appointments'))
    
    # GET request
    doctor_id = request.args.get('doctor_id')
    doctor = None
    available_slots = []
    
    if doctor_id:
        doctor = Doctor.query.get(doctor_id)
        today = date.today()
        next_week = today + timedelta(days=7)
        
        available_slots = DoctorAvailability.query.filter(
            and_(
                DoctorAvailability.doctor_id == doctor_id,
                DoctorAvailability.available_date >= today,
                DoctorAvailability.available_date <= next_week,
                DoctorAvailability.is_booked == False
            )
        ).order_by(DoctorAvailability.available_date, DoctorAvailability.start_time).all()
    
    doctors = Doctor.query.filter_by(is_available=True).all()
    return render_template('patient/book_appointment.html',
                         doctors=doctors,
                         selected_doctor=doctor,
                         available_slots=available_slots)


@patient_bp.route('/appointments')
@login_required
@patient_required
def appointments():
    """List all patient's appointments"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    status_filter = request.args.get('status', '')
    query = Appointment.query.filter_by(patient_id=patient.id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    appointments = query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    
    return render_template('patient/appointments.html',
                         appointments=appointments,
                         status_filter=status_filter)


@patient_bp.route('/appointments/<int:id>/cancel', methods=['POST'])
@login_required
@patient_required
def cancel_appointment(id):
    """Cancel appointment"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.filter_by(id=id, patient_id=patient.id).first_or_404()
    
    if appointment.status != 'booked':
        flash('Only booked appointments can be cancelled.', 'danger')
        return redirect(url_for('patient.appointments'))
    
    appointment.status = 'cancelled'
    appointment.updated_at = datetime.utcnow()
    db.session.commit()
    
    flash('Appointment cancelled successfully.', 'info')
    return redirect(url_for('patient.appointments'))


@patient_bp.route('/appointments/<int:id>/reschedule', methods=['GET', 'POST'])
@login_required
@patient_required
def reschedule_appointment(id):
    """Reschedule appointment"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.filter_by(id=id, patient_id=patient.id).first_or_404()
    
    if appointment.status != 'booked':
        flash('Only booked appointments can be rescheduled.', 'danger')
        return redirect(url_for('patient.appointments'))
    
    if request.method == 'POST':
        new_date_str = request.form.get('appointment_date')
        new_time_str = request.form.get('appointment_time')
        
        new_date = datetime.strptime(new_date_str, '%Y-%m-%d').date()
        new_time = datetime.strptime(new_time_str, '%H:%M').time()
        
        # Check for conflicts
        existing_appointment = Appointment.query.filter(
            and_(
                Appointment.doctor_id == appointment.doctor_id,
                Appointment.appointment_date == new_date,
                Appointment.appointment_time == new_time,
                Appointment.status == 'booked',
                Appointment.id != appointment.id
            )
        ).first()
        
        if existing_appointment:
            flash('This time slot is already booked. Please choose another time.', 'danger')
            return redirect(url_for('patient.reschedule_appointment', id=id))
        
        appointment.appointment_date = new_date
        appointment.appointment_time = new_time
        appointment.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Appointment rescheduled successfully!', 'success')
        return redirect(url_for('patient.appointments'))
    
    # Get available slots for the same doctor
    today = date.today()
    next_week = today + timedelta(days=7)
    
    available_slots = DoctorAvailability.query.filter(
        and_(
            DoctorAvailability.doctor_id == appointment.doctor_id,
            DoctorAvailability.available_date >= today,
            DoctorAvailability.available_date <= next_week,
            DoctorAvailability.is_booked == False
        )
    ).order_by(DoctorAvailability.available_date, DoctorAvailability.start_time).all()
    
    return render_template('patient/reschedule_appointment.html',
                         appointment=appointment,
                         available_slots=available_slots)


@patient_bp.route('/history')
@login_required
@patient_required
def history():
    """View treatment history"""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    # Get all completed appointments with treatments
    appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == patient.id,
            Appointment.status == 'completed'
        )
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('patient/history.html',
                         patient=patient,
                         appointments=appointments)
