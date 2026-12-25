import phonenumbers
from phonenumbers import (
    carrier, carrierdata, data, example_number, 
    format_by_pattern, format_number
)
from flask_login import current_user
from flask_wtf import FlaskForm, Form
from wtforms import (
    SearchField, SelectField, SelectMultipleField, StringField, 
    SubmitField, BooleanField, ColorField, DateField, 
    DateTimeField, DecimalField, DecimalRangeField, 
    DateTimeLocalField, EmailField, FieldList, FileField, 
    FloatField, IntegerField, IntegerRangeField, MonthField, 
    MultipleFileField, PasswordField, RadioField, TelField, 
    TextAreaField, TimeField, URLField, ValidationError, WeekField
)
from wtforms.validators import (
    DataRequired, AnyOf, MacAddress, InputRequired, EqualTo, 
    Length, NumberRange, Email
)

from ..models import Users, ElectralPositions, AdministrativeLevels, AdministrativeLocations

class LoginForm(FlaskForm):
    """
    """
    email_address = EmailField("Email Address", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired(), Length(8, 128)])
    remember_me = BooleanField("Keep me logged in.")
    submit = SubmitField("Login")

    def validate_email_address(self, field):
        if not Users.query.filter_by(email_address=field.data).scalar():
            raise ValidationError("Email address not registered!")


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField('Old password', validators=[DataRequired()])
    new_password = PasswordField('New password', validators=[
        DataRequired(), EqualTo('new_password2', message='Passwords must match.')
    ])
    new_password2 = PasswordField('Confirm new password', validators=[DataRequired()])
    submit = SubmitField('Change password')

    def validate_old_password(self, field):
        if not current_user.verify_password(field.data):
            raise ValidationError('Invalid old password.')

    def validate_new_password(self, field):
        if self.old_password.data == field.data:
            raise ValidationError('New password is the same as old password.')


class ResetPasswordRequestForm(FlaskForm):
    email_address = StringField('Email', validators=[DataRequired(), Length(1, 64), Email()])
    submit = SubmitField('Reset password')

    def validate_email(self, field):
        if Users.query.filter_by(email=field.data).first() is None:
            raise ValidationError('Unknown email address.')


class ResetPasswordForm(FlaskForm):
    email_address = StringField('Email', validators=[DataRequired(), Length(1, 64), Email()])
    password = PasswordField(('New password'), validators=[
        DataRequired(), EqualTo('password2', message='Passwords must match.')
    ])
    password2 = PasswordField('Confirm password', validators=[DataRequired()])
    submit = SubmitField('Reset password')

    def validate_email(self, field):
        if Users.query.filter_by(email=field.data.lower()).first() is None:
            raise ValidationError('Unknown email address.')


class UserRegistrationForm(FlaskForm):
    """
    """
    name = StringField("Name", validators=[DataRequired()])
    phone_number = TelField("Phone Number", validators=[DataRequired(), Length(10, 10)])
    email_address = EmailField("Email Address", validators=[DataRequired()])
    electral_position_id = SelectField(
        "Electral Position", 
        choices=lambda : [
            (position.id, position.name) for position in ElectralPositions.query.all()
        ],
        validators=[
            DataRequired()
        ]
    )
    administrative_location_id = SelectField(
        ""
    )
    password = PasswordField("Password", validators=[DataRequired(), Length(8, 128)])
    confirm_password = PasswordField("Confirm Password", validators=[
        DataRequired(), 
        EqualTo('password', message="Passwords must match.")
    ])
    submit = SubmitField("Register")

    def validate_email_address(self, field):
        if Users.query.filter_by(email_address=field.data).scalar():
            raise ValidationError("Email address already registered!")

    def validate_phone_number(self, field):
        try:
            # Parse assuming local region defaults to Kenya ("KE") if country code is missing
            parsed = phonenumbers.parse(field.data, "KE")
            
            # 1. First, make sure the number structure is structurally valid
            if not phonenumbers.is_valid_number(parsed):
                raise ValidationError("This phone number is invalid.")
            
            # 2. Extract the carrier network
            network = phonenumbers.carrier.name_for_number(parsed, "en")
            
            # 3. Restrict submission if the user isn't on Safaricom (since it's an M-Pesa route)
            if network.lower() != "safaricom":
                raise ValidationError(f"M-Pesa payments require a Safaricom number. Detected network: {network}")
                
        except Exception:
            raise ValidationError("Unable to process number format. Please use a format like +2547XXXXXXXX.")

        # Standardize format to E.164 (+2547XXXXXXXX) for consistent database storing/checking
        formatted_num = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


        phone_registered = Users.query.filter_by(phone_number=formatted_num).scalar()
        if phone_registered:
            raise ValidationError("Phone number already registered!")

        field.data = formatted_num

