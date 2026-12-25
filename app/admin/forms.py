from flask import current_app
from flask_wtf import FlaskForm, Form
from wtforms import (
    SearchField, SelectField, SelectMultipleField, StringField, 
    SubmitField, BooleanField, ColorField, DateField, 
    DateTimeField, DecimalField, DecimalRangeField, 
    DateTimeLocalField, EmailField, FieldList, FileField, FormField,
    FloatField, HiddenField, IntegerField, IntegerRangeField, MonthField, 
    MultipleFileField, PasswordField, RadioField, TelField, 
    TextAreaField, TimeField, URLField, ValidationError, WeekField, widgets
)
from wtforms.validators import (
    DataRequired, AnyOf, MacAddress, InputRequired, EqualTo, Length,
)

import phonenumbers
from ..models import Users


class MultiCheckboxField(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()


class RegistrationForm(FlaskForm):
    """
    """
    name = StringField("Name", validators=[DataRequired()])
    phone_number = TelField("Phone Number", validators=[DataRequired(), Length(10, 10)])
    email_address = EmailField("Email Address", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired(), Length(8, 128)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo('password', message="Passwords must match.")])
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

