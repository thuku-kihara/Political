# celery_worker.py
import os
from gevent import monkey
monkey.patch_all()
from psycogreen.gevent import patch_psycopg
patch_psycopg()


from app import create_app
from app.extensions import celery_app

# 1. Create a dummy Flask app to populate Celery's configuration
# This is safe because Celery calls this after setting up its own process
# def init_flask_context():
#     return flask_app

config_name = os.getenv("FLASK_ENV")
flask_app = create_app("development")
# 2. Tell Celery how to find your Flask application context
# Celery looks for a global 'celery_app' variable to execute
# flask_context = init_flask_context()


# *** to run celery ***
# celery -A celery_worker.celery_app worker --pool=gevent --concurrency=10 -E -l info

#  celery -A celery_worker.celery_app worker --pool=eventlet --concurrency=10 -E -l info

# *** to run flower ***
# celery -A celery_worker.celery_app flower
