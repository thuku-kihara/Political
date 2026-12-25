import os

from flask import (
    render_template, abort, flash, url_for, 
    current_app, get_flashed_messages, send_file, 
    send_from_directory, jsonify, make_response, 
    redirect, request, session
)
from flask_login import (
    login_required, current_user
)

from . import blueprint
from ..models import Chats

# @blueprint.before_app_request
# def before_app_request():
#     """
#     """
#     if current_user.is_authenticated:
#         return redirect(url_for(f'{current_user.type}.dashboard'))

@blueprint.route('/manifest.json')
def manifest():
    return send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'admin'), 
        'manifest.json',
        mimetype='application/json'
    )

@blueprint.route('/sw.js')
def sw():
    """
    """
    headers = {
        'Content-Type': 'application/javascript',
        'Service-Worker-Allowed': '/',
        'Cache-Control': 'no-cache, no-store, must-revalidate'
    }
    response = make_response(send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'admin'), 
        'sw.js'
    ))
    response.headers.update(headers)
    return response

@blueprint.route('/admin.js')
def app_js():
    """
    """
    response = make_response(send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'admin'), 
        'admin.js'
    ))
    return response

@blueprint.route("/favicon.png")
def favicon():
    """
    """
    response = make_response(send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'assets', 'images', 'favicon'), 
        'favicon.png'
    ))
    return response

@blueprint.route('/')
def index():
    context = {
        "title": "home"
    }

    template = render_template('index.html', **context)
    return make_response(template)
from uuid6 import uuid7
@blueprint.route('/messages', methods=["GET", "POST"])
def messages():
    if request.method == "POST":
        chat = Chats()
        form_data = request.data
        chat.create({
            "id": uuid7(),
            "message": form_data.message,
            
        })
