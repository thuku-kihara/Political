from sqlalchemy import event

# from app.models import B2CTransactions

# # This hook listens for changes to the B2CTransactions table
# @event.listens_for(B2CTransactions.result_code, 'set')
# def create_ledger_entry_on_callback(target, value, oldvalue, initiator):
#     """
#     Fires automatically when result_code changes. 
#     'target' is the instance of B2CTransactions being updated.
#     """
#     # Only populate the other table if the M-Pesa transaction just completed successfully
#     if value == 0 and oldvalue != 0:
#         # Get the active database session
#         session = event.object_session(target)
        
#         # Instantiate a completely separate table record
#         new_log = FinancialLedger(
#             transaction_type="B2C_PAYOUT",
#             amount=target.amount,
#             reference=target.receiver_phone_number
#         )
        
#         # Add it to the pipeline to save automatically
#         session.add(new_log)
