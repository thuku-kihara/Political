from celery import Celery, Task
from flask import Flask
from flask_wtf import CSRFProtect 
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from flask_bcrypt import Bcrypt
from flask_bootstrap5 import Bootstrap
from flask_cors import CORS 
from redis import Redis


bcrypt = Bcrypt()
bootstrap = Bootstrap()
celery_app = Celery()
cors = CORS()
csrf = CSRFProtect()
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login" 
migrate = Migrate()
# redis_session = FlaskRedis()
db_cache = Redis(host='127.0.0.1', port=6379, db=3, decode_responses=True)
flask_session_cache = Redis(host='127.0.0.1', port=6379, db=0, decode_responses=True)
server_session = Session()
socket_io = SocketIO()


def celery_init_app(app: Flask) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args: object, **kwargs: object) -> object:
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app.name = app.name
    celery_app.task_cls = FlaskTask
    celery_app.config_from_object(app.config["CELERY"])
    celery_app.set_default()
    app.extensions["celery"] = celery_app
    return celery_app

def register_extensions(app):
    """
    """
    bcrypt.init_app(app)
    bootstrap.init_app(app)
    celery_init_app(app)
    cors.init_app(app, resources={
        r"/mpesa/*": {
            "origins": "*"
        }
    })
    socket_io.init_app(
        app,
        message_queue=app.config["REDIS_SOCKETIO_URL"],
        async_mode="gevent"
    )
    csrf.init_app(app)
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    server_session.init_app(app)
