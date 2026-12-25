
# from .mpesa_models import (
#     # MpesaConfigs, 
#     # MpesaTransactions, B2CTransactions, 
#     # B2BTransactions, C2BTransactions
# )
# **** urls to have ****

# -----------   BusinessPayBill -----------
# QueueTimeOutURL:  "http://0.0.0.0:0000/ResultsListener.php"(
#           A URL that will be used to notify your system
#           in case the request times out before processing.
# )
# ResultURL:        "http://0.0.0.0:8888/TimeOutListener.php" (
#           A URL that will be used to send transaction 
#           results after processing.
# )


# -----------   b2c -----------
# ResultURL:        
from flask import request, jsonify
from . import blueprint
# from ..extensions import csrf

# @csrf.exempt
@blueprint.route("/time_out_url", methods=["GET", "POST"])
def b2c_timeout():
    """
    """
    data = request.get_json()
    print(data)
    return data


# @csrf.exempt
@blueprint.route('/callbacks/result', methods=["POST"])
def b2c_callback():
    """
    Asynchronous webhook endpoint for M-Pesa B2C callback payloads.
    Safaricom expects a 'Success' response status acknowledgement.
    """
    # 1. Parse incoming JSON body
    print(request.get_json())
    data = request.get_json(silent=True)
    
    if not data or 'Result' not in data:
        # Invalid payload layout sent to the server
        return jsonify({"ResultCode": 1, "ResultDesc": "Invalid Payload Structure"}), 400

    result = data['Result']
    result_code = result.get('ResultCode')
    result_desc = result.get('ResultDesc')
    originator_conversation_id = result.get('OriginatorConversationID')
    conversation_id = result.get('ConversationID')
    transaction_id = result.get('TransactionID')

    # 2. Check if transaction was successful (ResultCode 0 means Success)
    if result_code == 0:
        print(f"Success: Payout {transaction_id} completed successfully.")

        # Extract metadata (Amount, Phone number, Receipt parameters)
        result_parameters = result.get('ResultParameters', {}).get('ResultParameter', [])

        # Parse key-value metadata arrays safely
        meta_data = {item['Key']: item.get('Value') for item in result_parameters}

        # Example extracted variables:
        amount = meta_data.get('TransactionAmount')
        receiver = meta_data.get('ReceiverPartyPublicName')
        balance = meta_data.get('B2CUtilityAccountAvailableFunds')

        print(f"Disbursed KES {amount} to {receiver}. Remaining Utility Balance: KES {balance}")

        # TODO: Update your internal database to mark this payout transaction as COMPLETED

    else:
        # Failed transactions (e.g., Rule violations, Insufficient account balance, Invalid phone number)
        print(f"Failed: Transaction rejected with code {result_code}. Reason: {result_desc}")

        # TODO: Update your internal database to mark this payout transaction as FAILED

    # 3. Always return Safaricom's specific JSON acknowledgement to stop retries
    return jsonify({
        "ResultCode": 0,
        "ResultDesc": "Confirmation received successfully"
    }), 200
