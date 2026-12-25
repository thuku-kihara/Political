from flask import current_app
from sqlalchemy import (
    Column, Integer, DateTime, 
    Float, Boolean, Text, String, UUID
)
from sqlalchemy.orm import validates
from sqlalchemy.ext.declarative import declared_attr
from uuid6 import uuid7

# local imports
from ..mixins import Model
from ..utils import reference_col, relationship


# class MpesaConfigs(Model):
#     """
#     """
#     __tablename__ = "mpesa_configs"
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
#     business_id = reference_col('businesses', nullable=False)
#     short_code = Column(String, nullable=False, unique=True)
#     consumer_secret = Column(String, nullable=False, unique=True)
#     consumer_key = Column(String, nullable=False, unique=True)
#     passkey = Column(Text, nullable=False, unique=True)
#     initiator_name = Column(String)
#     security_credential = Column(Text, nullable=False, unique=True)
#     environment = Column(
#         String, nullable=False, 
#         default=lambda: "sandbox" if current_app.debug else "production"
#     )
#     business = relationship('businesses', back_ref='mpesa_configs')


# class MpesaTransactions(Model):
#     """
#     """
#     __abstract__ = True
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
#     config_initiator_id = reference_col('mpesa_configs', nullable=False)
#     transaction_confirmed = Column(Boolean, default=False)
#     transaction_reversed = Column(Boolean, default=False)
#     transaction_time = Column(DateTime)
#     transaction_type = Column(String, nullable=False)

#     @declared_attr
#     def config_initiator(cls):
#         return relationship(
#             'MpesaConfigs', 
#             back_ref=f"{cls.__tablename__}_records"
#         )
    
#     __mapper_args__ = {
#         "polymorphic_on": transaction_type
#     }


# class B2CTransactions(MpesaTransactions):
#     """
#     request_body = {
#         "OriginatorConversationID": "600997_Test_32et3241ed8yu",
#         "InitiatorName": "testapi",
#         "SecurityCredential": "RC6E9WDxXR4b9X2c6z3gp0oC5Th ==",
#         "CommandID": "BusinessPayment",
#         "Amount": "10",
#         "PartyA": "600992",
#         "PartyB": "254705912645",
#         "Remarks": "remarked",
#         "QueueTimeOutURL": "https://mydomain.com/path",
#         "ResultURL": "https://mydomain.com/path"
#     }
#     response_body = {
#         "OriginatorConversationID": "600997_Test_32et3241ed8yu",
#         "ConversationID": "AG_20231121_00006f3e0be4f3c0d8b",
#         "ResponseCode": "0",
#         "ResponseDescription": "Success"
#     }
#     callback_body = {
#         "OriginatorConversationID": "600997_Test_32et3241ed8yu",
#         "ConversationID": "AG_20231121_00006f3e0be4f3c0d8b",
#         "TransactionID": "SG632NMUAB",
#         "ResultCode": 0,
#         "ResultDesc": "The service request is processed successfully.",
#         "ResultParameters": {
#       "ResultParameter": [
#         {
#           "Key": "TransactionAmount",
#           "Value": 10
#         },
#         {
#           "Key": "TransactionReceipt",
#           "Value": "SG632NMUAB"
#         },
#         {
#           "Key": "ReceiverPartyPublicName",
#           "Value": "254705912645 - NICHOLAS JOHN SONGOK"
#         },
#         {
#           "Key": "TransactionCompletedDateTime",
#           "Value": "06.07.2024 22:48:52"
#         },
#         {
#           "Key": "B2CUtilityAccountAvailableFunds",
#           "Value": 8959269.6
#         },
#         {
#           "Key": "B2CWorkingAccountAvailableFunds",
#           "Value": 1199371.0
#         },
#         {
#           "Key": "B2CRecipientIsRegisteredCustomer",
#           "Value": "Y"
#         },
#         {
#           "Key": "B2CChargesPaidAccountAvailableFunds",
#           "Value": -1980.0
#         }
#       ]
#     }
#     """
#     __tablename__ = "b2c_transactions"
#     originator_conversation_id = Column(String, nullable=False)
#     # initiator_name = Column(String, nullable=False) (current business name)
#     command_id = Column(String, nullable=False)
#     amount = Column(Float, nullable=False)
#     party_b = Column(String, nullable=False)
#     remarks = Column(String, nullable=False)
#     response_code = Column(Integer)
#     response_description = Column(String)
#     status = Column(String, nullable=False, default=("pending"))

#     @validates('response_code')
#     def update_status_on_result(self, _, value):
#         """
#         Dynamically updates the transaction status whenever result_code is set.
#         """
#         if value is None:
#             self.status = "pending"
#         elif value == 0:
#             self.status = "completed"
#         else:
#             self.status = "failed"
#         return value

#     __mapper_args__ = {
#         "polymorphic_identity": "b2c",
#         "concrete": True
#     }


# class B2BTransactions(MpesaTransactions):
#     """
#     This is initiated by the current business to receive money from another 
#     business. The request body is sent to the mpesa api and the response 
#     body is returned. The callback body is sent to the callback url 
#     specified in the request body.

#     request_body = {
#         "primaryShortCode":"000001",
#         "receiverShortCode":"000002",
#         "amount":"100",
#         "paymentRef":"paymentRef",
#         "callbackUrl":"http://..../result",
#         "partnerName":"Vendor",
#         "RequestRefID":"{{random Unique Identifer For Each Request}}",
#     }
#     response_body = {
#         "code": "0",
#         "status":"USSD Initiated Successfully",
#     }
#     callback_body = {  
#         "resultCode":"0",    
#         "resultDesc":"The service request is processed successfully.",    
#         "amount":"71.0",    
#         "requestId":"404e1aec-19e0-4ce3-973d-bd92e94c8021",    
#         "resultType":"0",    
#         "conversationID":"AG_20230426_2010434680d9f5a73766",    
#         "transactionId":"RDQ01NFT1Q",    
#         "status":"SUCCESS",    
#     }
#     """
#     __tablename__ = "b2b_transactions"

#     # sender_short_code = Column(String, nullable=False) (the current business)
#     receiver_short_code = Column(Integer, nullable=False)
#     amount = Column(Float, nullable=False)
#     # payment_ref = Column(String, nullable=False) ()
#     # partner_name = Column(String, nullable=False) (name of the business initiating the transaction)
#     request_ref_id = Column(String, nullable=False, unique=True)
#     conversation_id = Column(String, nullable=False)
#     result_type = Column(Integer)
#     transaction_id = Column(String, unique=True)
#     result_code = Column(Integer)
#     result_desc = Column(String)
#     status = Column(String, nullable=False, default=("pending"))

#     remarks = Column(String, nullable=False)

#     @validates('result_code')
#     def update_status_on_result(self, _, value):
#         """
#         Dynamically updates the transaction status whenever result_code is set.
#         """
#         if value is None:
#             self.status = "pending"
#         elif value == 0:
#             self.status = "completed"
#         else:
#             self.status = "failed"
#         return value
#     # transaction_id = Column(String, unique=True)

#     __mapper_args__ = {
#         "polymorphic_identity": "b2b",
#         "concrete": True
#     }


# class C2BTransactions(MpesaTransactions):
#     """
#         {
#             "TransactionType": "Pay Bill",
#             "TransID": "RKL51ZDR4F",
#             "TransTime": "20231121121325",
#             "TransAmount": "5.00",
#             "BusinessShortCode": "600966",
#             "BillRefNumber": "Sample Transaction",
#             "InvoiceNumber": "",
#             "OrgAccountBalance": "25.00",
#             "ThirdPartyTransID": "",
#             "MSISDN": "2547 ***** 126",
#             "FirstName": "NICHOLAS",
#             "MiddleName": "",
#             "LastName": ""
#         }
#     """
#     __tablename__ = "c2b_transactions"
#     amount = Column(Float, nullable=False)
#     transaction_id = Column(String, unique=True)
#     transaction_time = Column(DateTime, nullable=False)
#     bill_ref_number = Column(String, nullable=False)
#     org_account_balance = Column(Float, nullable=False)
#     msisdn = Column(String, nullable=False)
#     first_name = Column(String, nullable=False)
#     middle_name = Column(String)
#     last_name = Column(String, nullable=False)

#     __mapper_args__ = {
#         "polymorphic_identity": "c2b",
#         "concrete": True
#     }
    
