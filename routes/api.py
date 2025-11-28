"""REST API endpoints for Hospital Management System"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import db, User, Doctor, Patient, Department, Appointment, Treatment, DoctorAvailability
from datetime import datetime, date, timedelta
from sqlalchemy import and_, or_

api_bp = Blueprint('api', __name__, url_prefix='/api')


# Decorator for API authentication
def api_auth_required(f):
    """Ensure user is authenticated for API access"""
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function


# Department Endpoints
@api_bp.route('/departments', methods=['GET'])
@api_auth_required
def get_departments():
    """Get all departments"""
    departments = Department.query.all()
    return jsonify({
        'departments': [{
            'id': dept.id,
            'name': dept.name,
            'description': dept.description,
            'doctor_count': len(dept.doctors)
        } for dept in departments]
    })


@api_bp.route('/departments/<int:id>', methods=['GET'])
@api_auth_required
def get_department(id):
    """Get single department"""
    dept = Department.query.get_or_404(id)
    return jsonify({
        'id': dept.id,
        'name': dept.name,
        'description': dept.description,
        'doctor_count': len(dept.doctors),
        'doctors': [{'id': d.id, 'name': d.user.username} for d in dept.doctors]
    })


# Doctor Endpoints
@api_bp.route('/doctors', methods=['GET'])
@api_auth_required
def get_doctors():
    """Get all doctors with optional filters"""
    search = request.args.get('search', '')
    department_id = request.args.get('department_id', '')
    
    query = Doctor.query.filter_by(is_available=True)
    
    if search:
        query = query.join(User).join(Department).filter(
            or_(
                User.username.ilike(f'%{search}%'),
                Doctor.specialization.ilike(f'%{search}%'),
                Department.name.ilike(f'%{search}%')
            )
        )
    
    if department_id:
        query = query.filter_by(department_id=department_id)
    
    doctors = query.all()
    
    return jsonify({
        'doctors': [{
            'id': doc.id,
            'name': doc.user.username,
            'email': doc.user.email,
            'specialization': doc.specialization,
            'department': doc.department.name,
            'experience_years': doc.experience_years,
            'contact': doc.contact
        } for doc in doctors]
    })


@api_bp.route('/doctors/<int:id>', methods=['GET'])
@api_auth_required
def get_doctor(id):
    """Get single doctor details"""
    doctor = Doctor.query.get_or_404(id)
    
    # Get availability
    today = date.today()
    next_week = today + timedelta(days=7)
    availability = DoctorAvailability.query.filter(
        and_(
            DoctorAvailability.doctor_id == id,
            DoctorAvailability.available_date >= today,
            DoctorAvailability.available_date <= next_week,
            DoctorAvailability.is_booked == False
        )
    ).all()
    
    return jsonify({
        'id': doctor.id,
        'name': doctor.user.username,
        'email': doctor.user.email,
        'specialization': doctor.specialization,
        'department': doctor.department.name,
        'qualification': doctor.qualification,
        'experience_years': doctor.experience_years,
        'contact': doctor.contact,
        'availability': [{
            'date': str(slot.available_date),
            'start_time': str(slot.start_time),
            'end_time': str(slot.end_time)
        } for slot in availability]
    })


# Patient Endpoints
@api_bp.route('/patients', methods=['GET'])
@api_auth_required
@login_required
def get_patients():
    """Get all patients (admin/doctor only)"""
    if current_user.role not in ['admin', 'doctor']:
        return jsonify({'error': 'Unauthorized'}), 403
    
    patients = Patient.query.all()
    return jsonify({
        'patients': [{
            'id': p.id,
            'name': p.user.username,
            'email': p.user.email,
            'contact': p.contact,
            'gender': p.gender,
            'blood_group': p.blood_group
        } for p in patients]
    })


# Appointment Endpoints
@api_bp.route('/appointments', methods=['GET'])
@api_auth_required
def get_appointments():
    """Get appointments for current user"""
    status = request.args.get('status', '')
    
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        query = Appointment.query.filter_by(patient_id=patient.id)
    elif current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        query = Appointment.query.filter_by(doctor_id=doctor.id)
    elif current_user.role == 'admin':
        query = Appointment.query
    else:
        return jsonify({'error': 'Unauthorized'}), 403
    
    if status:
        query = query.filter_by(status=status)
    
    appointments = query.order_by(Appointment.appointment_date.desc()).all()
    
    return jsonify({
        'appointments': [{
            'id': apt.id,
            'patient': apt.patient.user.username,
            'doctor': apt.doctor.user.username,
            'department': apt.department.name,
            'date': str(apt.appointment_date),
            'time': str(apt.appointment_time),
            'status': apt.status,
            'reason': apt.reason
        } for apt in appointments]
    })


@api_bp.route('/appointments/<int:id>', methods=['GET'])
@api_auth_required
def get_appointment(id):
    """Get single appointment details"""
    appointment = Appointment.query.get_or_404(id)
    
    # Authorization check
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if appointment.patient_id != patient.id:
            return jsonify({'error': 'Unauthorized'}), 403
    elif current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        if appointment.doctor_id != doctor.id:
            return jsonify({'error': 'Unauthorized'}), 403
    elif current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    result = {
        'id': appointment.id,
        'patient': appointment.patient.user.username,
        'doctor': appointment.doctor.user.username,
        'department': appointment.department.name,
        'date': str(appointment.appointment_date),
        'time': str(appointment.appointment_time),
        'status': appointment.status,
        'reason': appointment.reason
    }
    
    if appointment.treatment:
        result['treatment'] = {
            'diagnosis': appointment.treatment.diagnosis,
            'prescription': appointment.treatment.prescription,
            'notes': appointment.treatment.notes
        }
    
    return jsonify(result)


@api_bp.route('/appointments', methods=['POST'])
@api_auth_required
def create_appointment():
    """Create new appointment (patient only)"""
    if current_user.role != 'patient':
        return jsonify({'error': 'Only patients can book appointments'}), 403
    
    if current_user.is_blacklisted:
        return jsonify({'error': 'Account restricted'}), 403
    
    data = request.get_json()
    
    # Validation
    required_fields = ['doctor_id', 'appointment_date', 'appointment_time']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    doctor = Doctor.query.get(data['doctor_id'])
    
    if not doctor:
        return jsonify({'error': 'Doctor not found'}), 404
    
    try:
        appointment_date = datetime.strptime(data['appointment_date'], '%Y-%m-%d').date()
        appointment_time = datetime.strptime(data['appointment_time'], '%H:%M').time()
    except ValueError:
        return jsonify({'error': 'Invalid date or time format'}), 400
    
    # Check for double booking
    existing = Appointment.query.filter(
        and_(
            Appointment.doctor_id == data['doctor_id'],
            Appointment.appointment_date == appointment_date,
            Appointment.appointment_time == appointment_time,
            Appointment.status == 'booked'
        )
    ).first()
    
    if existing:
        return jsonify({'error': 'Time slot already booked'}), 409
    
    # Create appointment
    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=data['doctor_id'],
        department_id=doctor.department_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        reason=data.get('reason', ''),
        status='booked'
    )
    
    db.session.add(appointment)
    db.session.commit()
    
    return jsonify({
        'message': 'Appointment created successfully',
        'appointment_id': appointment.id
    }), 201


# Statistics Endpoint
@api_bp.route('/stats', methods=['GET'])
@api_auth_required
def get_stats():
    """Get system statistics (admin only)"""
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    total_doctors = Doctor.query.filter_by(is_available=True).count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    pending_appointments = Appointment.query.filter_by(status='booked').count()
    completed_appointments = Appointment.query.filter_by(status='completed').count()
    
    return jsonify({
        'total_doctors': total_doctors,
        'total_patients': total_patients,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'completed_appointments': completed_appointments
    })
