from flask import Blueprint

blueprint = Blueprint('agent', __name__)

from . import (
    forms, 
    views
)