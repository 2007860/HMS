"""Validation utilities for HMS"""
import re
from datetime import datetime, date, time


def validate_email(email):
    """Validate email format"""
    if not email:
        return False, "Email is required"
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"
    
    return True, ""


def validate_phone(phone):
    """Validate phone number (should be 10 digits)"""
    if not phone:
        return True, ""  # Phone is optional in some cases
    
    # Remove spaces and dashes
    phone_cleaned = re.sub(r'[\s\-\(\)]', '', phone)
    
    if not phone_cleaned.isdigit():
        return False, "Phone number must contain only digits"
    
    if len(phone_cleaned) < 10 or len(phone_cleaned) > 15:
        return False, "Phone number must be between 10 and 15 digits"
    
    return True, ""


def validate_date_format(date_str, field_name="Date"):
    """Validate date string format (YYYY-MM-DD)"""
    if not date_str:
        return False, f"{field_name} is required"
    
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True, ""
    except ValueError:
        return False, f"Invalid {field_name} format. Use YYYY-MM-DD"


def validate_time_format(time_str, field_name="Time"):
    """Validate time string format (HH:MM)"""
    if not time_str:
        return False, f"{field_name} is required"
    
    try:
        datetime.strptime(time_str, '%H:%M')
        return True, ""
    except ValueError:
        return False, f"Invalid {field_name} format. Use HH:MM (24-hour)"


def validate_password(password):
    """Validate password strength"""
    if not password:
        return False, "Password is required"
    
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    
    return True, ""


def validate_username(username):
    """Validate username format"""
    if not username:
        return False, "Username is required"
    
    if len(username) < 3:
        return False, "Username must be at least 3 characters long"
    
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, "Username can only contain letters, numbers, and underscores"
    
    return True, ""


def validate_required_field(value, field_name):
    """Validate that a required field is not empty"""
    if value is None or (isinstance(value, str) and not value.strip()):
        return False, f"{field_name} is required"
    return True, ""


def validate_positive_integer(value, field_name):
    """Validate that value is a positive integer"""
    try:
        int_value = int(value)
        if int_value < 0:
            return False, f"{field_name} must be a positive number"
        return True, ""
    except (ValueError, TypeError):
        return False, f"{field_name} must be a valid number"


def validate_date_not_past(date_value, field_name="Date"):
    """Validate that date is not in the past"""
    if isinstance(date_value, str):
        try:
            date_value = datetime.strptime(date_value, '%Y-%m-%d').date()
        except ValueError:
            return False, f"Invalid {field_name} format"
    
    if date_value < date.today():
        return False, f"{field_name} cannot be in the past"
    
    return True, ""


def sanitize_input(text):
    """Sanitize text input to prevent XSS"""
    if not text:
        return text
    
    # Remove any HTML tags
    text = re.sub(r'<[^>]*>', '', str(text))
    
    # Remove script tags and content
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    return text.strip()
