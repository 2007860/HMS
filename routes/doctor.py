from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, Doctor, Patient, Appointment, Treatment, DoctorAvailability, User
from utils.decorators import doctor_required
from utils.validators import validate_required_field, sanitize_input
from datetime import datetime, date, time, timedelta
from sqlalchemy import and_

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@doctor_bp.route('/dashboard')
@login_required
@doctor_required
def dashboard():
    """Doctor dashboard"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    
    # Today's appointments
    today = date.today()
    todays_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date == today,
            Appointment.status == 'booked'
        )
    ).all()
    
    # Upcoming appointments (next 7 days)
    next_week = today + timedelta(days=7)
    upcoming_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date.between(today, next_week),
            Appointment.status == 'booked'
        )
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).all()
    
    # Total patients
    total_patients = db.session.query(Appointment.patient_id).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().count()
    
    return render_template('doctor/dashboard.html',
                         doctor=doctor,
                         todays_appointments=todays_appointments,
                         upcoming_appointments=upcoming_appointments,
                         total_patients=total_patients)


@doctor_bp.route('/appointments')
@login_required
@doctor_required
def appointments():
    """List all doctor's appointments"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    status_filter = request.args.get('status', '')
    
    query = Appointment.query.filter_by(doctor_id=doctor.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    appointments = query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    
    return render_template('doctor/appointments.html', 
                         appointments=appointments, 
                         status_filter=status_filter)


@doctor_bp.route('/appointments/<int:id>')
@login_required
@doctor_required
def appointment_detail(id):
    """View appointment details"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.filter_by(id=id, doctor_id=doctor.id).first_or_404()
    
    # Get patient's previous appointments with this doctor
    previous_appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == appointment.patient_id,
            Appointment.doctor_id == doctor.id,
            Appointment.status == 'completed',
            Appointment.id != appointment.id
        )
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('doctor/appointment_detail.html',
                         appointment=appointment,
                         previous_appointments=previous_appointments)


@doctor_bp.route('/appointments/<int:id>/complete', methods=['POST'])
@login_required
@doctor_required
def complete_appointment(id):
    """Mark appointment as completed and add treatment"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.filter_by(id=id, doctor_id=doctor.id).first_or_404()
    
    diagnosis = request.form.get('diagnosis')
    prescription = request.form.get('prescription')
    notes = request.form.get('notes')
    
    if not diagnosis:
        flash('Diagnosis is required to complete appointment.', 'danger')
        return redirect(url_for('doctor.appointment_detail', id=id))
    
    # Update appointment status
    appointment.status = 'completed'
    appointment.updated_at = datetime.utcnow()
    
    # Create treatment record
    treatment = Treatment(
        appointment_id=appointment.id,
        diagnosis=diagnosis,
        prescription=prescription,
        notes=notes
    )
    db.session.add(treatment)
    db.session.commit()
    
    flash('Appointment completed and treatment recorded.', 'success')
    return redirect(url_for('doctor.appointments'))


@doctor_bp.route('/appointments/<int:id>/cancel', methods=['POST'])
@login_required
@doctor_required
def cancel_appointment(id):
    """Cancel appointment"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.filter_by(id=id, doctor_id=doctor.id).first_or_404()
    
    appointment.status = 'cancelled'
    appointment.updated_at = datetime.utcnow()
    db.session.commit()
    
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('doctor.appointments'))


@doctor_bp.route('/availability', methods=['GET', 'POST'])
@login_required
@doctor_required
def availability():
    """Manage doctor's availability"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        # Clear existing availability
        DoctorAvailability.query.filter_by(doctor_id=doctor.id).delete()
        
        # Add new availability slots
        for i in range(7):
            date_key = f'date_{i}'
            if request.form.get(date_key):
                available_date = datetime.strptime(request.form.get(date_key), '%Y-%m-%d').date()
                
                # Get time slots
                start_times = request.form.getlist(f'start_time_{i}[]')
                end_times = request.form.getlist(f'end_time_{i}[]')
                
                for start_str, end_str in zip(start_times, end_times):
                    if start_str and end_str:
                        start_time = datetime.strptime(start_str, '%H:%M').time()
                        end_time = datetime.strptime(end_str, '%H:%M').time()
                        
                        slot = DoctorAvailability(
                            doctor_id=doctor.id,
                            available_date=available_date,
                            start_time=start_time,
                            end_time=end_time
                        )
                        db.session.add(slot)
        
        db.session.commit()
        flash('Availability updated successfully!', 'success')
        return redirect(url_for('doctor.availability'))
    
    # Get current availability
    today = date.today()
    next_week = today + timedelta(days=7)
    current_availability = DoctorAvailability.query.filter(
        and_(
            DoctorAvailability.doctor_id == doctor.id,
            DoctorAvailability.available_date >= today,
            DoctorAvailability.available_date <= next_week
        )
    ).order_by(DoctorAvailability.available_date, DoctorAvailability.start_time).all()
    
    # Generate next 7 days
    next_7_days = [(today + timedelta(days=i)) for i in range(7)]
    
    return render_template('doctor/availability.html',
                         doctor=doctor,
                         current_availability=current_availability,
                         next_7_days=next_7_days)


@doctor_bp.route('/patients')
@login_required
@doctor_required
def patients():
    """List all patients assigned to doctor"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    
    # Get unique patients who have appointments with this doctor
    patients = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    
    return render_template('doctor/patients.html', patients=patients, doctor=doctor)


@doctor_bp.route('/patients/<int:id>/history')
@login_required
@doctor_required
def patient_history(id):
    """View patient's complete consolidated treatment history"""
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    patient = Patient.query.get_or_404(id)
    
    # Get ALL completed appointments across all doctors (consolidated view)
    all_appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == patient.id,
            Appointment.status == 'completed'
        )
    ).order_by(Appointment.appointment_date.desc()).all()
    
    # Get appointments with current doctor only
    doctor_appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == patient.id,
            Appointment.doctor_id == doctor.id,
            Appointment.status == 'completed'
        )
    ).order_by(Appointment.appointment_date.desc()).all()
    
    # Total appointments count
    total_appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id
    ).count()
    
    return render_template('doctor/patient_history.html',
                         patient=patient,
                         all_appointments=all_appointments,
                         doctor_appointments=doctor_appointments,
                         total_appointments=total_appointments,
                         doctor=doctor)
