from flask import (
    render_template, abort, flash, url_for, 
    current_app, get_flashed_messages, send_file, 
    send_from_directory, jsonify, make_response, 
    redirect, request, session
)
from flask_login import (
    login_required, current_user
)

import os
from . import blueprint
from ..models import Users 

# @blueprint.before_request
# def before_request():
#     """
#     """
#     if not current_user.is_authenticated:
#         return redirect(url_for('auth.login'))
#     if not current_user.type == "agent":
#         return redirect(url_for(f"{current_user.type}.dashboard"))

@blueprint.route('/manifest.json')
@login_required
def manifest():
    return send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'employee'), 
        'manifest.json',
        mimetype='application/json'
    )

@blueprint.route('/sw.js')
@login_required
def sw():
    """
    """
    headers = {
        'Content-Type': 'application/javascript',
        'Service-Worker-Allowed': f'{blueprint.url_prefix}/',
        'Cache-Control': 'no-cache, no-store, must-revalidate'
    }
    response = make_response(send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'employee'), 
        'sw.js'
    ))
    response.headers.update(headers)
    return response


@blueprint.route('/')
@login_required
def dashboard():
    """
    """
    users = [
        {"name": "John Doe", "email": "john@example.com"},
        {"name": "Jane Smith", "email": "jane@example.com"}
    ]
    context = {
        "title": "welcome",
        "users": users
    }
    template = render_template('dashboard.html', **context)
    return make_response(template)
