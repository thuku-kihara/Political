from flask import current_app, request, session
from flask_login import current_user
from flask_session import base, cachelib, redis

from .models import History, Sessions

def register_request_contexts(app):
    """
    """
    # app.after_app_request
    # app.after_request
    # app.before_app_request
    # app.before_request
    # app.record
    # app.record_once

    @app.after_request
    def register_visited_page(self):
        """
        """
        print(f"{session.sid}")
        current_session = Sessions.query.filter_by(
            flask_session_id=session.sid
        ).first()
        if current_session:
            current_session.history.create({
                "session_id": session.sid,
                "visited_url": request.url,
                "activity": "visitation"
            })

        