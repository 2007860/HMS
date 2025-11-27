# Hospital Management System

A comprehensive web-based Hospital Management System built with Flask, designed to manage doctors, patients, appointments, and medical records efficiently.

## 🏥 Features

### Admin Features
- View dashboard with comprehensive statistics
- Manage departments (add, view)
- Manage doctors (add, edit, deactivate)
- Manage patients (view, edit, deactivate)
- View and filter all appointments
- Full control over system operations

### Doctor Features
- Personal dashboard with appointment overview
- View today's and upcoming appointments
- Complete appointments with treatment details (diagnosis, prescription, notes)
- View assigned patients and their medical history
- Manage availability schedule for next 7 days
- Cancel appointments if needed

### Patient Features
- Search and browse available doctors by name, specialization, or department
- View doctor profiles with availability status
- Book appointments with preferred doctors
- View upcoming and past appointments
- Reschedule or cancel appointments
- Access complete medical history with treatment details
- Update personal profile information

## 🛠️ Technology Stack

- **Backend:** Flask (Python web framework)
- **Database:** SQLite with Flask-SQLAlchemy ORM
- **Authentication:** Flask-Login with role-based access control
- **Frontend:** Bootstrap 5, HTML5, CSS3, JavaScript
- **Icons:** Bootstrap Icons

## 📋 Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

## 🚀 Installation

1. **Clone or download the project**
   ```bash
   cd path/to/pro1
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # Activate virtual environment
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install required packages**
   ```bash
   pip install -r requirements.txt
   ```

## 💻 Running the Application

1. **Start the Flask development server**
   ```bash
   python app.py
   ```

2. **Access the application**
   - Open your web browser
   - Navigate to: `http://127.0.0.1:5000`

3. **Default Admin Credentials**
   - Username: `admin`
   - Password: `admin123`

## 📁 Project Structure

```
pro1/
├── app.py                      # Main application file
├── config.py                   # Configuration settings
├── models.py                   # Database models
├── requirements.txt            # Python dependencies
├── routes/
│   ├── __init__.py
│   ├── auth.py                # Authentication routes
│   ├── admin.py               # Admin routes
│   ├── doctor.py              # Doctor routes
│   └── patient.py             # Patient routes
├── templates/
│   ├── base.html              # Base template
│   ├── auth/                  # Authentication templates
│   ├── admin/                 # Admin templates
│   ├── doctor/                # Doctor templates
│   └── patient/               # Patient templates
├── static/
│   ├── css/
│   │   └── style.css          # Custom styles
│   └── js/
│       └── main.js            # JavaScript utilities
└── utils/
    └── decorators.py          # Role-based decorators
```

## 🗄️ Database Schema

The system uses SQLite with the following main models:

- **User:** Base user model with role-based authentication
- **Department:** Medical departments/specializations
- **Doctor:** Doctor profiles linked to departments
- **Patient:** Patient profiles with medical information
- **Appointment:** Appointments between patients and doctors
- **Treatment:** Treatment records for completed appointments
- **DoctorAvailability:** Doctor scheduling for the next 7 days

## 🔐 User Roles

### Admin
- Full system access
- Manages all users and appointments
- Cannot be deactivated

### Doctor
- Manages own appointments and availability
- Views assigned patients
- Records treatment information

### Patient
- Books and manages appointments
- Views personal medical history
- Updates profile information

## 🎯 Key Functionalities

### Appointment Management
- **Booking:** Patients can book appointments with available doctors
- **Conflict Prevention:** System prevents double-booking
- **Rescheduling:** Patients can reschedule appointments
- **Cancellation:** Both doctors and patients can cancel appointments
- **Status Tracking:** Appointments tracked as 'booked', 'completed', or 'cancelled'

### Medical Records
- Comprehensive treatment history
- Diagnosis and prescription tracking
- Patient medical information (blood group, DOB, etc.)
- Chronological record access

### Availability Management
- Doctors set availability for next 7 days
- Time slot management
- Real-time availability display for patients

## 🔒 Security Features

- Password hashing with Werkzeug
- Role-based access control
- Session management with Flask-Login
- Protected routes with decorators
- CSRF protection

## 📝 Usage Guide

### For Administrators
1. Login with admin credentials
2. Add departments via Departments page
3. Add doctors with their specializations
4. Monitor system through dashboard
5. Manage users as needed

### For Doctors
1. Login with doctor credentials
2. Set availability schedule
3. View and manage appointments
4. Complete appointments with treatment details
5. Access patient medical history

### For Patients
1. Register a new account or login
2. Search for doctors by specialization/department
3. Book appointments with available doctors
4. Manage appointments (view, reschedule, cancel)
5. Access medical history

## 🐛 Troubleshooting

### Database Issues
- Delete `hospital.db` file and restart the application
- Database will be recreated automatically with default admin user

### Port Already in Use
- Change the port in `app.py`:
  ```python
  app.run(debug=True, port=5001)  # Change 5000 to another port
  ```

### Module Not Found Errors
- Ensure virtual environment is activated
- Reinstall requirements: `pip install -r requirements.txt`

## 📄 License

This project is created for educational purposes.

## 👥 Support

For issues or questions, please refer to the documentation or contact the development team.

## 🎓 Development

This Hospital Management System was developed as part of an Application Development course project, demonstrating full-stack web development skills with Python Flask.

---

**Note:** This is a demonstration/educational project. For production use, additional security measures, testing, and deployment configurations would be required.
