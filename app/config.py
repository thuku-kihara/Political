from environs import Env
from dotenv import load_dotenv
import os, sys, redis

load_dotenv()
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

env = Env()
env.read_env()


class BaseConfig:
    """
    - For services you will not be using in your application, Comment
     them out and they will not be imported.
    """
    AFRICASTALKING_API_KEY = "atsk_25f5b8295232864c671caa265f87983c870ef32b520f4ebc430f6a00d3b072d4677f5402"
    AFRICASTALKING_SHORT_CODE = 55997
    AFRICASTALKING_USER_NAME = "SANDBOX"
    # AFRICASTALKING_APP_NAME = "SANDBOX"

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SECRET_KEY = env.str("SECRET_KEY")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # BOOTSTRAP_SERVE_LOCAL = True
    # BOOTSTRAP_USE_MINIFIED = True
    SEND_FILE_MAX_AGE_DEFAULT = env.int("SEND_FILE_MAX_AGE_DEFAULT")
    BCRYPT_LOG_ROUNDS = env.int("BCRYPT_LOG_ROUNDS")
    # DEBUG_TB_INTERCEPT_REDIRECTS = False
    CACHE_TYPE = "redis" 
    REDIS_URL = env.str("REDIS_URL")
    SESSION_TYPE = CACHE_TYPE
    SESSION_REDIS = redis.from_url(f"{REDIS_URL}/0")
    # SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "app_db.sql")
    SQLALCHEMY_DATABASE_URI = "postgresql+psycopg2://postgres:kk22@localhost:5432/political"
    REDIS_SOCKETIO_URL = f"{REDIS_URL}/1"
    DB_CACHE = f"{REDIS_URL}/3"
    CELERY = {
        "broker_url": f"{REDIS_URL}/2",
        "result_backend": f"{REDIS_URL}/2"
    }

    # MPESA_CALLBACK_ENDPOINT = env.str("MPESA_CALLBACK_ENDPOINT")
    # *** M-Pesa api service urls   ***
    MPESA_BASE_URL = env.str("MPESA_BASE_URL")
    MPESA_AUTH_URL = f"{MPESA_BASE_URL}{env.str('MPESA_AUTH_URL')}"
    MPESA_B2C_URL = f"{MPESA_BASE_URL}{env.str('MPESA_B2C_URL')}"
    # MPESA_B2B_URL="/mpesa/b2b/v1/paymentrequest"
    # MPESA_C2B_URL="/mpesa/c2b/v2/registerurl"
    # MPESA_REVERSEAL_URL="/mpesa/v1/reversal"
    # ADMIN_TEL = '0799582648'


class DevConfig(BaseConfig):
    """
    """
    DEBUG = True
    # DEBUG_TB_ENABLED = DEBUG
    # SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(basedir, "app_db.sql")


class ProdConfig(BaseConfig):
    """
    """
    DEBUG = False
    # DEBUG_TB_ENABLED = DEBUG
    # SQLALCHEMY_DATABASE_URI = env.str('SQLALCHEMY_DATABASE_URI')


config_options = {
    'development': DevConfig(),
    'production': ProdConfig()
}
