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
from ..auth.forms import UserRegistrationForm

from ..models import Agents, ContactList, Sms
from ..tasks import send_sms

# @blueprint.before_request
# def before_request():
#     """
#     """
#     if not current_user.is_authenticated:
#         return redirect(url_for('auth.login'))
#     if not current_user.type == "admin":
#         return redirect(url_for(f"{current_user.type}.dashboard"))

@blueprint.route('/manifest.json')
@login_required
def manifest():
    return send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'admin'), 
        'manifest.json',
        mimetype='application/json'
    )

@blueprint.route('/sw.js')
@login_required
def admin_sw():
    """
    """
    headers = {
        'Content-Type': 'application/javascript',
        'Service-Worker-Allowed': '/admin/',
        'Cache-Control': 'no-cache, no-store, must-revalidate'
    }
    response = make_response(send_from_directory(
        os.path.join(current_app.config["BASE_DIR"], 'static', 'js', 'admin'), 
        'sw.js'
    ))
    response.headers.update(headers)
    return response

# blueprint.add_app_template_global(current_user, "current_user")

@blueprint.route('/')
@login_required
def dashboard():
    """
    """
    contacts = [contact.to_json() for contact in ContactList.query.all()],
    # contacts = [contact.to_json() for contact in ContactList.query.filter_by(candidate_id=current_user.candidate_id).all()],
    context = {
        "title": "welcome",
        "contacts": contacts,
        "sms_texts": Sms.query.filter_by(sender_id=current_user.id).all(),
        "contacts_count": len(contacts),
        "current_user": current_user
    }

    template = render_template('admin/dashboard.html', **context)
    return make_response(template)

@blueprint.route('/register-admin', methods=["GET", "POST"])
@login_required
def register_admin():
    """
    """
    if current_user and current_user.is_authenticated:
        flash('You are currently logged in to your account.', 'primary')
        return redirect(url_for(f'{current_user.type}.dashboard'))
    
    context = {
        "title": 'Login Page'
    }
    form = UserRegistrationForm()
    context["form"] = form
    if form.validate_on_submit():
        user = Agents()
        payload = {
            "name": form.name.data,
            "phone_number": form.phone_number.data,
            "password_hash": form.password_hash.data
        }
        user.create_async(**payload)
        # user.set_password(form.password_hash.data)
        new_user = user.save()
        print(new_user)
        if new_user:        
            flash(f'{new_user.name} has been successfully registered.', 'success')
            return redirect(url_for('auth.login'))
        flash('There was an error in saving the user.', 'warning')
    login_page = render_template('auth/register.html', **context)
    return make_response(login_page)

@blueprint.route('/contacts/pull', methods=["GET"])
@login_required
def pull_contacts():
    from_time = request.args.get('since')
    # Implementation for pulling contact data
    pass

@blueprint.route("/contacts")
@login_required
def contacts():
    """
    """
    pass

@blueprint.route("/sms", methods=["POST"])
@login_required
def send_sms():
    """
    """
    sms_form_data = request.form.items()
    message = sms_form_data["message"]
    recepients = sms_form_data.recepients
    return send_sms.delay(recepients, message)
