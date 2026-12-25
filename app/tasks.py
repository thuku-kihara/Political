from celery import shared_task
from flask import url_for, json
# from mpesa import STKPush, B2C, C2B, Auth
from sqlalchemy.exc import IntegrityError

from .extensions import db_cache, db
from .utils import SmsService

@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def async_db_write_task(self, action, table_name, data, record_id=None):
    """
    Handles background transactional writes directly into PostgreSQL.
    Cleans up poisoned Redis cache states immediately upon data integrity violations.
    """
    # Model = getattr(db.Model, model_class)
    # print("model created: ", dir(Model))
    # Track the active cache key we are operating against
    # 1. Find the model matching __tablename__ dynamically
    Model = None
    for mapper_class in db.Model.registry._class_registry.values():
        if hasattr(mapper_class, '__tablename__') and mapper_class.__tablename__ == table_name:
            Model = mapper_class
            break
    target_id = record_id or data.get('id')
    cache_key = f"cache:{Model.__tablename__}:{target_id}" if target_id else None

    try:
        if action == 'create':
            new_record = Model(**data)
            print(new_record, data )
            new_record.save()

        elif action == 'update' and record_id:
            print(f"*** Updating {Model.__tablename__} with ID {record_id} and data {data} ***")
            record = Model.get_by_id(record_id)
            if record:
                record.update(**data)
        
        # Optional: Broadcast a success event to a user notification queue if needed
        return {"status": "success", "id": target_id}
        
    except IntegrityError as exc:
        db.session.rollback()
        
        # 1. IMMEDIATE EVICTION: Eliminate the poisoned cache key so the application
        # stops serving non-existent or conflicting structural data.
        if cache_key:
            db_cache.delete(cache_key)
            
        # 2. LOG & ALERT: Push a structural failure log entry to your diagnostic system
        error_msg = str(exc.orig) # Pulls the raw Postgres driver error (e.g., Key (email)=(...) already exists)
        print(f"CRITICAL: Asynchronous write failed for {Model.__tablename__}. Evicted {cache_key}. Reason: {error_msg}")
        
        # 3. NOTIFY FRONTEND: Push a simple failure event payload to a Redis Pub/Sub stream 
        # or list. A WebSocket server (like Flask-SocketIO) reads this to alert the user's UI.
        notification_payload = {
            "event": "db_write_failed",
            "model": Model.__tablename__,
            "id": target_id,
            "error": "Data validation failed. Please check for duplicate entries."
        }
        db_cache.publish(f"user_notifications:{data.get('user_id', 'global')}", json.dumps(notification_payload))
        
        # Do NOT retry IntegrityErrors because a duplicate database key will never magically fix itself
        return {"status": "failed", "reason": "integrity_error", "error": error_msg}

    except Exception as exc:
        # For non-integrity errors (like temporary Postgres network timeouts), safely rollback and retry
        db.session.rollback()
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2, default_retry_delay=5)
def send_sms(self, message, recepients):
    try:
        sms = SmsService()
        return sms.send(recepients, message)
    except Exception as exc:
        raise self.retry(exc=exc)

# def b_2_c(conversation_id, amount:int, party_b:int):
#     """
#     configure client_key and client_secret from mpesa daraja.
#     """
#     base_url = "https://sandbox.safaricom.co.ke"
#     auth = Auth(
#         base_url = f"{base_url}",
#         client_key = "W8pqgviAxql50XPRogTfubRxn75TvoqGMd3WM5Qi5xXWr7yx",
#         client_secret = "Q0Y5MtDNX69N8V6fDaBs81RZyaoUvjHdn1KysgUQCHBQ9UplCFQHO7L2t0whjyW6"
#     )
#     access_token = auth.get_token()
#     print(dir(access_token))
#     b2c = B2C(f'{base_url}/mpesa/b2c/v3/paymentrequest', access_token)
#     payload = b2c.create_payload({
#         "OriginatorConversationID": str(conversation_id), # generated from system
#         "InitiatorName": "Zawadi Bora Investments", # name of my business
#         "SecurityCredential": "RC6E9WDxXR4b9X2c6z3gp0oC5Th ==", # encrypted password from daraja portal
#         "CommandID": "BusinessPayment",
#         "Amount": amount,
#         "PartyA": 174379,
#         "PartyB": party_b,
#         "Remarks": "", # description of payment (0 - 100) characters
#         "QueueTimeOutURL": f"http://127.0.0.1:5000{url_for('mpesa.timeout')}",
#         "ResultURL": f"http://127.0.0.1:5000{url_for('mpesa.b2c_callback')}"
#     })
#     response = b2c.make_payment(payload)
#     print(response)
#     return response
