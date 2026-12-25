from flask import (
    render_template, abort, flash, url_for, 
    current_app, get_flashed_messages, send_file, 
    send_from_directory, jsonify, make_response, 
    redirect, request, session
)
from flask_login import (
    current_user, login_required, login_user, logout_user
)

from . import blueprint
from .forms import LoginForm, UserRegistrationForm, ChangePasswordForm
from ..models import Users, Candidates


@blueprint.route('/login', methods=["GET", "POST"])
def login():
    """
    """
    if current_user and current_user.is_authenticated:
        flash('You are currently logged in to your account.', 'primary')
        return redirect(url_for(f'{current_user.type}.dashboard'))
    context = {
        "title": "Login Page",
    }
    form = LoginForm()
    context["form"] = form
    if form.validate_on_submit():
        user = Users.query.filter_by(email_address=form.email_address.data).scalar()
        if user.type == 'admin':
            user = user.admin
        elif user.type == 'candidate':
            user = user.candidate
        else:
            user = user.agent
        print(user, request.args.get('next'))
        if login_user(user, form.remember_me.data):
            user.sessions.create({
                "flask_session_id": session.sid,
                "user_id": user.id,
                "is_permanent": form.remember_me.data,
                "user_agent": request.user_agent
            })
            flash(f'Welcome {user.first_name}', 'success')
            if request.args.get("next"):
                return redirect(request.args.get("next"))
            return redirect(url_for(f'{user.type}.dashboard'))
        flash('Invalid phone number or password.', 'danger')
        
    login_page = render_template('auth/login.html', **context)
    return make_response(login_page)


@blueprint.route('/register', methods=["GET", "POST"])
def register():
    """
    """
    context = {
        "title": "Candidate Registration", 
    }
    admin_form = UserRegistrationForm()
    if admin_form.validate_on_submit():
        admin = Candidates()
        admin_form.populate_obj(admin)
        admin.save()
    registration_page = render_template('auth/register_admin.html', **context)
    return make_response(registration_page)


@blueprint.route('/confirm/<token>')
@login_required
def confirm(token):
    if current_user.confirmed:
        return redirect(url_for('main.index'))
    if current_user.confirm_registration(token):
        flash('You have confirmed your account. Thanks!')
    else:
        flash('The confirmation link is invalid or has expired.')
    return redirect(url_for('main.index'))


@blueprint.route('/confirm')
@login_required
def resend_confirmation():
    if current_user.confirmed:
        return redirect(url_for('main.index'))
    token = current_user.generate_token()
    # send_email.delay(
    #     recipients=[current_user.email],
    #     subject='Confirm your account',
    #     body=render_template('auth/email/confirm.txt', user=current_user, token=token),
    #     html=render_template('auth/email/confirm.html', user=current_user, token=token)
    # )
    # flash('A new confirmation email has been sent to you by email.')
    return redirect(url_for('auth.confirm',token=token))


@blueprint.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.password = form.new_password.data
        current_user.save()
        flash('Your password has been updated.')
        return redirect(request.args.get('next') or url_for('main.index'))
    return render_template('auth/change_password.html', form=form)

@blueprint.route('/forgot_password', methods=['GET', 'POST'])
@login_required
def forgot_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.password = form.new_password.data
        current_user.save()
        flash('Your password has been updated.')
        return redirect(request.args.get('next') or url_for('main.index'))
    return render_template('auth/change_password.html', form=form)

@blueprint.route('/logout')
@login_required
def logout():
    """
    """
    # current_session = current_user.sessions.query.filter_by(flask_sessions_id=session.sid).scalar()
    # if current_session:
    #     current_session.update({"logged_out": True})
    logout_user()
    return redirect(url_for('auth.login'))

