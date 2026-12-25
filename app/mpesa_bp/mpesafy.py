# lib imports
import base64, pytz, uuid, requests, datetime
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.x509 import load_der_x509_certificate, load_pem_x509_certificate
from flask import current_app, url_for, json
from requests.auth import HTTPBasicAuth


def generate_mpesa_timestamp():
    """
    Generates a 14-digit timestamp string formatted exactly as required by M-Pesa.
    Must be in East Africa Time (EAT), which is UTC+3.
    Format: YYYYMMDDHHmmss
    """
    eat_timezone = pytz.timezone('Africa/Nairobi')
    current_time = datetime.datetime.now(eat_timezone)
    return current_time.strftime("%Y%m%d%H%M%S")

def generate_originator_conversation_id(prefix="AG"):
    """
    Generates a unique tracking identifier to use as OriginatorConversationID.
    Structure: PREFIX_YYYYMMDD_UniqueHash
    """
    eat_timezone = pytz.timezone('Africa/Nairobi')
    date_str = datetime.datetime.now(eat_timezone).strftime("%Y%m%d")
    unique_hash = uuid.uuid4().hex[:16] # 16-character unique hex
    return f"{prefix}_{date_str}_{unique_hash}"

class Mpesa:
    """
    """
    def __init__(self, mpesa_consumer_key:str, mpesa_consumer_secret:str):
        # get mpesa auth_token for current_request.
        # consider for development or production environment configuration.
        # self.access_token = requests.get(
        #     current_app.config.get("MPESA_AUTH_URL"), 
        #     auth=HTTPBasicAuth(mpesa_consumer_key, mpesa_consumer_secret)
        # ).json()['access_token']
        # print(self.access_token)
        # self.headers = {
        #     "Authorization": f"Bearer {self.access_token}",
        #     "Content-Type": "application/json"
        # }
        self.mpesa_consumer_key =  mpesa_consumer_key
        self.mpesa_consumer_secret = mpesa_consumer_secret

    def get_access_token(self):
        """
            Dynamically fetches a fresh access token. 
            M-Pesa tokens expire every 60 minutes.
        """
        try:
            response = requests.get(
                current_app.config.get("MPESA_AUTH_URL"), 
                auth=HTTPBasicAuth(self.mpesa_consumer_key, self.mpesa_consumer_secret),
                timeout=10
            )
            response.raise_for_status()
            access_token = response.json()['access_token']
            print(f"Access token: {access_token}")
            return access_token
        except Exception as e:
            current_app.logger.error(f"Failed to fetch M-Pesa token: {str(e)}")
            raise e

    def b2c(
            self, initiator_name:str, SecurityCredential:str, 
            short_code:int, CommandID:str, Amount:int, PartyB:int, Remarks:str
        ):
        """
        """
        conversation_id = generate_originator_conversation_id()
        print(f"Conversation-ID: {conversation_id}")
        payload = {
            "OriginatorConversationID": conversation_id,
            "InitiatorName": initiator_name,
            "SecurityCredential": SecurityCredential,
            "CommandID": CommandID,  # Options: SalaryPayment, BusinessPayment, PromotionPayment
            "Amount": Amount,
            "PartyA": short_code,  # Your Business Shortcode
            "PartyB": PartyB,  # Recipient Phone Number (Format: 2547XXXXXXXX)
            "Remarks": Remarks,
            "QueueTimeOutURL": "https://astronomy-tidings-dares.ngrok-free.dev/mpesa/time_out_url",
            "ResultURL": "https://astronomy-tidings-dares.ngrok-free.dev/mpesa/callbacks/result"
        }
        print("payload: ", payload)
        print(current_app.config.get("MPESA_B2C_URL"))
        transaction_response = requests.post(
            current_app.config.get("MPESA_B2C_URL"), 
            json=payload, 
            headers = {
                "Authorization": f"Bearer {self.get_access_token()}",
                "Content-Type": "application/json"
            }
        )

        print(f"transaction_response: {transaction_response.json()}")
        return transaction_response.json()

    def c2b(
            self, initiator_name, ValidationURL, ResponseType, 
            ShortCode, CommandID, Amount, Msisdn, BillRefNumber
        ):
        """
        """
        payload = {
            "ConfirmationURL": initiator_name,
            "ValidationURL": ValidationURL,
            "ResponseType": ResponseType,  # 
            "ShortCode": ShortCode,  # 
            "CommandID": CommandID,  # 
            "Amount": Amount,
            "Msisdn": Msisdn,  # Phone Number (Format: 2547XXXXXXXX)
            "BillRefNumber": BillRefNumber, # For paybill numbers only. null for till.
            "Occasion": "just testing"
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_C2B_URL"), 
            json=payload, 
            headers=self.headers
        )
        return transaction_response.json()

    def express(
            self, BusinessShortCode, Password, Timestamp, 
            TransactionType, Amount, PartyA, PartyB, PhoneNumber, 
            CallBackURL, AccountReference, TransactionDesc
        ):
        """
        """
        payload = {
            "BusinessShortCode": BusinessShortCode,
            "Password": Password,
            "Timestamp": Timestamp,
            "TransactionType": TransactionType,
            "Amount": Amount,
            "PartyA": PartyA,
            "PartyB": PartyB,
            "PhoneNumber": PhoneNumber,
            "CallBackURL": CallBackURL,
            "AccountReference": AccountReference,
            "TransactionDesc": TransactionDesc
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_EXPRESS_URL"), 
            json=payload, 
            headers=self.headers
        )
        return transaction_response.json()

    def balance(
            self, Initiator, SecurityCredential, CommandID, PartyA, 
            Remarks, IdentifierType, QueueTimeOutURL, ResultURL
        ):
        """
        """
        payload = {
            "Initiator": Initiator,
            "SecurityCredential": "SAFVNChNHfVtXEZMBuVo+a1Hwr+DtrUVN3zVg==",
            "CommandID": "AccountBalance",
            "PartyA": PartyA,
            "IdentifierType": IdentifierType,
            "Remarks": Remarks,
            "QueueTimeOutURL": QueueTimeOutURL,
            "ResultURL": ResultURL
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_BALANCE_URL"), 
            json=payload, 
            headers=self.headers
        )
        return transaction_response.json()

    def reversal(
            self, Initiator, SecurityCredential, 
            CommandID, TransactionID, Amount, ReceiverParty
        ):
        """
        """
        payload = {
            "Initiator": Initiator,
            "SecurityCredential": SecurityCredential,
            "CommandID": CommandID,
            "TransactionID": TransactionID,
            "Amount": Amount,
            "ReceiverParty": ReceiverParty,
            "RecieverIdentifierType": "11",
            "Remarks": "Payment reversal",
            "ResultURL": "https://mydomain.com/reversal/result",
            "QueueTimeOutURL": "https://mydomain.com/reversal/queue",
            
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_REVERSAL_URL"), 
            json=payload, 
            headers=self.headers
        )
        return transaction_response.json()

    def transaction_status(
            self, Initiator, SecurityCredential, CommandID, TransactionID, 
            OriginalConversationID, PartyA, Remarks="OK", Occasion="OK"
        ):
        """
        """
        payload = {
            "Initiator": Initiator,
            "SecurityCredential": SecurityCredential,
            "CommandID": CommandID,
            "TransactionID": TransactionID,
            "OriginalConversationID": OriginalConversationID,
            "PartyA": PartyA,
            "IdentifierType": "4",
            "ResultURL": "http://myservice:8080/transactionstatus/result",
            "QueueTimeOutURL": "http://myservice:8080/timeout",
            "Remarks": Remarks,
            "Occasion": Occasion
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_TRANSACTION_STATUS_URL"), 
            json=payload, 
            headers=self.headers
        )
        return transaction_response.json()

    def generate_security_credential(self, initiator_password, cert_file_path):
        """Encrypts the plain text Initiator Password using Safaricom's Public Key.

        Handles both .cer (binary DER) and .pem (text) certificates automatically.
        """
        # Read the certificate file
        with open(cert_file_path, "rb") as cert_file:
            cert_data = cert_file.read()

        # Safaricom certificates are often distributed as binary DER (.cer) files,
        # but some wrappers use PEM. We support both layouts here.
        try:
            certificate = load_der_x509_certificate(cert_data)
        except Exception:
            certificate = load_pem_x509_certificate(cert_data)

        # Extract the public key component
        public_key = certificate.public_key()

        # Encrypt explicitly using PKCS1v1.5 padding scheme as mandated by Daraja
        encrypted_bytes = public_key.encrypt(
            initiator_password.encode("utf-8"),
            padding.PKCS1v15(),  # DO NOT use padding.OAEP()
        )

        # Base64 encode the final encrypted binary signature
        security_credential = base64.b64encode(encrypted_bytes).decode("utf-8")
        return security_credential

    def b2b(
            self, initiator_name, initiator_password, cert_file_path,
            short_code, command_id, amount, PartyB, Remarks
        ):
        """
        """
        security_credential = self.generate_security_credential(initiator_password, cert_file_path)
        payload = {    
            "Initiator": initiator_name,
            "SecurityCredential": security_credential,
            "CommandID": command_id,
            "SenderIdentifierType": "4",
            "RecieverIdentifierType": "4",
            "Amount": amount,
            "PartyA":"123456",
            "PartyB":"000000",
            "AccountReference":"353353",
            "Requester":"254700000000",
            "Remarks":"OK",
            "QueueTimeOutURL":"http://0.0.0.0:0000/ResultsListener.php",
            "ResultURL":"http://0.0.0.0:8888/TimeOutListener.php",
        }
        transaction_response = requests.post(
            current_app.config.get("MPESA_B2B_URL"), 
            json=json.loads(payload), 
            headers=self.headers
        )
        return transaction_response.json()


def b_2_c():
    """
    """
    with current_app.test_request_context():
        mp = Mpesa("W8pqgviAxql50XPRogTfubRxn75TvoqGMd3WM5Qi5xXWr7yx", "Q0Y5MtDNX69N8V6fDaBs81RZyaoUvjHdn1KysgUQCHBQ9UplCFQHO7L2t0whjyW6")
        return mp.b2c(
            "testapi", 
            "dZ9R23W5YQO5QpI7Z33sH057xHEd/n7pAmRL5OoqgnUB/ZiUbrtD4cMogmCyAF92/YbT+O9thVCXxCR/Eud1bg6Rf8nzAazCiJINT6DpjulNUwLaWVRCjyviuvf0wQVwrhj4TrZovRcvWcYyjIIebD5LxHDidJke2yl1uIYKqBdrXJadAJvZKZy3yytmOUboIdRKIPmk5qlfYs1tXY29VOD3tpdpaABk88FME+6fxKIi48i3k/8kdyAvEsAFySgm+ffgKi90KUaEsQrHrNLMFHb3aXrzuZ3sgR9k+GTw9rkjEP0LJ+NU4pORN0QZWf2eWdd41Da7BH8XITw9d/X2pg==", 
            600999,
            "PromotionPayment", 
            1,
            254708374149, 
            "kk22"
        )
