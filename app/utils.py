from africastalking import SMS, initialize
from flask import flash, current_app
from sqlalchemy import (
    Column, Integer, DateTime, Float, Boolean, Text, 
    ForeignKey, String
)


def flash_errors(form, category="warning"):
    """Flash all errors for a form."""
    for field, errors in form.errors.items():
        for error in errors:
            flash(f"{getattr(form, field).label.text} - {error}", category)

def reference_col(
        tablename, nullable=False, pk_name="id", 
        foreign_key_kwargs=None, column_kwargs=None
    ):
    """Column that adds primary key foreign key reference.

    Usage: ::

        category_id = reference_col('category')
        category = relationship('Category', backref='categories')
    """
    foreign_key_kwargs = foreign_key_kwargs or {}
    column_kwargs = column_kwargs or {}

    return Column(
        ForeignKey(f"{tablename}.{pk_name}", **foreign_key_kwargs),
        nullable=nullable,
        **column_kwargs,
    )


class SmsService:
    """
    """
    def __init__(self):
		# Set your app credentials
        self.sender = current_app.config["AFRICASTALKING_SHORT_CODE"]
        self.username = current_app.config["AFRICASTALKING_USER_NAME"]
        self.api_key = current_app.config["AFRICASTALKING_API_KEY"]
        
        # Initialize the SDK
        initialize(self.username, self.api_key)

        # Get the SMS service
        self.sms = SMS

    def send(self, recipients:list, message):
        try:
            response = self.sms.send(message, recipients, self.sender)
            print (response)
        except Exception as e:
            print ('Encountered an error while sending: %s' % str(e))
