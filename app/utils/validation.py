from datetime import date


def required_json():
    from flask import request
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("A valid JSON object is required")
    return data


def required_string(data, field, max_length=None):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    value = value.strip()
    if max_length and len(value) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters")
    return value


def optional_string(data, field, max_length=None):
    value = data.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    value = value.strip()
    if max_length and len(value) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters")
    return value or None


def integer(data, field, minimum=0):
    value = data.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{field} must be an integer greater than or equal to {minimum}")
    return value


def optional_float(data, field):
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number")
    return float(value)


def parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a valid YYYY-MM-DD date")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field} must be a valid YYYY-MM-DD date")
