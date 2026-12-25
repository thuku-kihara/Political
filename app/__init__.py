from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import config_options
from .extensions import register_extensions, csrf
# from .template_filters import register_jinja_filters
# from .request_contexts import register_request_contexts

def register_blueprints(app):
    """
    """
    from .main import blueprint as main_bp
    app.register_blueprint(main_bp, url_prefix='/')

    from .auth import blueprint as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from .mpesa_bp import blueprint as mpesa_bp
    app.register_blueprint(mpesa_bp, url_prefix='/mpesa')
    csrf.exempt(mpesa_bp)

    from .agent import blueprint as agent_bp
    app.register_blueprint(agent_bp, url_prefix='/agent')
    
    from .admin import blueprint as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    from .candidate import blueprint as candidate_bp
    app.register_blueprint(candidate_bp, url_prefix='/candidate')
    

def create_app(config_name):
    """
    """
    app = Flask(
        __name__, 
        static_folder='./static', 
        template_folder='./templates'
    )
    app.config.from_object(config_options[config_name])
    
    register_extensions(app)
    register_blueprints(app)
    # register_request_contexts(app)
    # register_jinja_filters(app)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    return app
