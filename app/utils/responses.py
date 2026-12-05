from flask import jsonify


def success(data=None, status=200, message=None):
    payload = {}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def error(message, status=400, errors=None):
    payload = {"error": {"message": message}}
    if errors:
        payload["error"]["details"] = errors
    return jsonify(payload), status
