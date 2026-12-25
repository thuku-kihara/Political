from flask import Blueprint

blueprint = Blueprint('candidate', __name__)

from . import (
    forms, 
    views
)