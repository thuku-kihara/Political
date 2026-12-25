from gevent import monkey
# from eventlet import monkey_patch
# patch app main thread process
monkey.patch_all()

# patch postgres for async
from psycogreen.gevent import patch_psycopg
patch_psycopg()

import os
from app import create_app

# Dynamically determine the config setting (defaults to development)
# config_name = os.getenv('FLASK_ENV')

app = create_app("development")


if __name__ == "__main__":
    from app.extensions import socket_io
    socket_io.run(app, host="127.0.0.1", port=5000, debug=app.config["DEBUG"], use_reloader=app.config["DEBUG"])


# *** to run flask app ***
# gunicorn --worker-class eventlet -w 1 --bind 127.0.0.1:5000 wsgi:app
# gunicorn -k geventwebsocket.gunicorn.workers.GeventWebSocketWorker -w 1 --bind 0.0.0.0:5000 wsgi:app
