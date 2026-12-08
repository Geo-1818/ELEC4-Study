"""Deliberately naive, insecure comparison only; never registered in the app."""

MONITORING = []
SECRET = "hard-coded-demo-secret"


def create_monitoring(record):
    # No validation, no database, no error handling.
    MONITORING.append(record)
    return {"message": "saved"}
