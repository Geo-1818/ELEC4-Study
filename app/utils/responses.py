from flask import jsonify


def success(data=None, status=200, message=None, pagination=None):
    payload = {}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    if pagination is not None:
        payload["pagination"] = pagination
    return jsonify(payload), status


def error(message, status=400, errors=None):
    payload = {"error": {"message": message}}
    if errors:
        payload["error"]["details"] = errors
    return jsonify(payload), status
