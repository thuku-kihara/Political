from datetime import datetime
from flask import current_app, request
from flask_login import UserMixin
from itsdangerous.serializer import Serializer
from sqlalchemy import (
    Column, Integer, DateTime, Float, Boolean, Text, 
    ForeignKey, String, UUID, JSON, func, and_
)
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import validates, relationship, backref
from uuid6 import uuid7
from werkzeug.security import generate_password_hash, check_password_hash

# local imports
from .extensions import login_manager
from .mixins import Model
from .utils import reference_col
from .pipes import parse_geo_string


class AccountingEntities(Model):
    """
    """
    __abstract__ = True
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    entity_type = Column(String, nullable=False)
    
    __mapper_args__ = {
        "polymorphic_on": entity_type
    }


class Users(UserMixin, Model):
    """
    """
    # __abstract__ = True
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone_number = Column(String, nullable=False, unique=True, index=True)
    email_address = Column(String, index=True, unique=False, nullable=False)
    authenticated = Column(Boolean, default=False)
    password_hash = Column(String, nullable=False)
    type = Column(String, nullable=False)

    __mapper_args__ = {
        "polymorphic_identity": "users",
        "polymorphic_on": type,
        # "concrete": True
    }

    @property
    def password(self):
        raise AttributeError('password is not a readable attribute')

    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password)

    # def is_online(self):
    #     """
    #     should source from redis for faster responses
    #     """
    #     return self.sessions.query.filter_by(is_online=True).all()

    def ping(self):
        """
        """
        session_id = request.sid
        current_session = self.sessions.query.filter_by(flask_session_id=session_id).scalar()
        return current_session.update({"last_seen": datetime.utcnow()})

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_token(self, expiration=3600, **kwargs):
        s = Serializer(current_app.secret_key, expiration)
        data = {'user_id': self.id}
        data.update(kwargs)
        return s.dumps(data)

    def confirm_token(self, token):
        s = Serializer(current_app.secret_key)
        try:
            data = s.loads(token)
        except:
            return False, None
        if data.get('user_id') != self.id:
            return False, data
        return True, data

    def confirm_registration(self, token):
        result, _ = self.confirm_token(token)
        if not result:
            return False
        self.confirmed = True
        self.save()
        return True

    @staticmethod
    @login_manager.user_loader
    def load_user(user_id:str):
        """
        """
        return Users.query.get(user_id)

    def is_authenticated(self):
        """Return True if the user is authenticated."""
        return self.authenticated

    def is_anonymous(self):
        """False, as anonymous users aren't supported."""
        return False

    def is_active(self):
        """True, as all users are active."""
        # sessions = self.sessions.query.filter_by().all()
        return True

    def __repr__(self):
        return f'<User {self.first_name}>'


class AdministrativeLevels(Model):
    """
    """
    __tablename__ = "administrative_levels"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False, unique=True, index=True)
    level_number = Column(Integer, nullable=False, unique=True)

    __cacheble_fields__ = ["id", "name", "level_number"]


class AdministrativeLocations(Model):
    """
    """
    __tablename__ = "administrative_locations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    administrative_level_id = reference_col("administrative_levels")
    name = Column(String, unique=True, nullable=False)
    parent_location_id = reference_col("administrative_locations", nullable=True)
    coords = Column(String, nullable=False, unique=True, index=True)
    administrative_level = relationship(
        "AdministrativeLevels", 
        backref=backref("administrative_locations")
    )
    parent_location = relationship(
        "AdministrativeLocations", 
        backref=backref("sub_locations"), 
        remote_side=[id]
    )

    __cacheble_fields__ = [
        "id", "name", "administrative_level_id", 
        "coords", "parent_location_id"
    ]
    # __indexes__ = []


class ElectralPositions(Model):
    """
    """
    __tablename__ = "electral_positions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False, unique=True, index=True)
    short_name = Column(String, nullable=False, unique=True, index=True)
    administrative_level_id = reference_col("administrative_levels")
    administrative_level = relationship(
        "AdministrativeLevels", 
        backref=backref("electral_position")
    )

    __cacheble_fields__ = [
        "id", "name", "short_name", "administrative_level_id"
    ]
    # __indexes__ = []


class Candidates(Users):
    """
    """
    __tablename__ = 'candidates'
    id = reference_col("users", column_kwargs={"primary_key": True})
    electral_position_id = reference_col("electral_positions")
    administrative_location_id = reference_col("administrative_locations")
    user = relationship(
        "Users", 
        backref=backref("electral_candidate")
    )
    electral_position = relationship(
        "ElectralPositions", 
        backref=backref("electral_candidates")
    )
    administrative_location = relationship(
        "AdministrativeLocations", 
        backref=backref("candidates")
    )

    # __cache_relations__ = []
    # __cache_ttl__ = 3600
    __cacheble_fields__ = [
        "id", "first_name", "type", "last_name", "phone_number", "email_address", 
        "electral_position_id", "administrative_location_id"
    ]
    __indexes__ = ["phone_number"] 

    __mapper_args__ = {
        "polymorphic_identity": "candidate"
    }


class Admins(Users):
    """
    """
    __tablename__ = 'admins'

    __indexes__ = ["phone_number", "email_address"] 
    id = reference_col("users", column_kwargs={"primary_key": True})
    candidate_id = reference_col("candidates")
    user = relationship(
        "Users", 
        backref=backref("admin"), 
        foreign_keys=[id]
    )
    candidate = relationship(
        "Candidates", 
        backref=backref("my_admins"), 
        foreign_keys=[candidate_id]
    )

    __cacheble_fields__ = [
        "id", "first_name", "type", "last_name", 
        "phone_number", "email_address", "candidate_id"
    ]
    # __indexes__ = []
    # __cache_relations__ = []

    __mapper_args__ = {
        "polymorphic_identity": "admin"
    }


class Agents(Users):
    """
    """
    __tablename__ = 'agents'
    id = reference_col("users", column_kwargs={"primary_key": True})
    candidate_id = reference_col("candidates")
    created_by_id = reference_col("candidates")
    created_by = relationship(
        "Candidates", 
        backref=backref("created_agents"), 
        foreign_keys=[created_by_id]
    )
    user = relationship(
        "Users", 
        backref=backref("agent")
    )
    candidate = relationship(
        "Candidates", 
        backref=backref("my_agents"), 
        foreign_keys=[candidate_id]
    )

    __cacheble_fields__ = [
        "id", "first_name", "type", "last_name", "phone_number", 
        "email_address", "candidate_id", "created_by_id"
    ]
    __indexes__ = ["phone_number"] 
    # __cache_relations__ = []

    __mapper_args__ = {
        "polymorphic_identity": "agent"
    }


class Teams(Model):
    """
    """
    __tablename__ = "teams"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False)
    created_by_id = reference_col("users")
    candidate_id = reference_col("candidates")
    candidate = relationship(
        "Candidates", 
        backref=backref("my_teams"),
        foreign_keys=[candidate_id]
    )
    created_by = relationship(
        "Users", 
        backref=backref("created_teams"),
        foreign_keys=[created_by_id]
    )

    __cacheble_fields__ = ["id", "name", "candidate_id", "created_by_id"]


class TeamMembers(Model):
    """
    """
    __tablename__ = "team_members"
    team_id = reference_col('teams', column_kwargs={"primary_key": True})
    member_id = reference_col('users', column_kwargs={"primary_key": True})
    added_by_id = reference_col("users")
    is_allowed = Column(Boolean, default=True)
    team = relationship(
        "Teams", 
        backref=backref("members")
    )
    member = relationship(
        "Users", 
        backref=backref("teams"), 
        foreign_keys=[member_id]
    )
    added_by = relationship(
        "Users", 
        backref=backref("added_team_members"), 
        foreign_keys=[added_by_id]
    )

    __cacheble_fields__ = [
        "team_id", "member_id", "added_by_id", "is_allowed"
    ]
    # __indexes__ = []


class Campains(Model):
    """
    """
    __tablename__ = "campains"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False)
    about = Column(Text, nullable=False)
    candidate_id = reference_col("candidates")
    created_by_id = reference_col("users")
    candidate = relationship(
        "Candidates", 
        backref=backref("campains"),
        foreign_keys=[candidate_id]
    )
    created_by = relationship(
        "Users", 
        backref=backref("created_campains"),
        foreign_keys=[created_by_id]
    )

    __cacheble_fields__ = [
        "id", "name", "about", "candidate_id", "created_by_id"
    ]


class TeamCampains(Model):
    """
    """
    __tablename__ = "team_campains"
    campain_id = reference_col("campains", column_kwargs={"primary_key": True})
    team_id = reference_col("teams", column_kwargs={"primary_key": True})
    assigned_by_id = reference_col("users")
    campain = relationship("Campains", backref=backref("teams"))
    team = relationship("Teams", backref=backref("campains"))
    assigned_by = relationship("Users", backref=backref("assigned_campains"))

    __cacheble_fields__ = ["campain_id", "team_id", "assigned_by_id"]


class Locations(Model):
    """
    """
    __tablename__ = "locations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    coords = Column(String, nullable=False)
    added_by_id = reference_col("users")
    added_by = relationship("Users", backref=backref("added_locations"))


# class CampainLocations(Model):
#     """
#     """
#     __tablename__ = "campain_locations"
#     campain_id = reference_col("campains", column_kwargs={"primary_key": True})
#     location_id = reference_col("locations", column_kwargs={"primary_key": True})


class Groups(Model):
    """
    """
    __tablename__ = "groups"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False)
    about = Column(String)
    profile_url = Column(String, unique=True)
    candidate_id = reference_col("candidates")
    created_by_id = reference_col("users")
    candidate = relationship(
        "Candidates", 
        backref=backref("groups_assosiated"),
        foreign_keys=[candidate_id]
    )
    created_by = relationship(
        "Users", 
        backref=backref('groups_created'),
        foreign_keys=[created_by_id]
    )

    __cacheble_fields__ = [
        "id", "name", "about", "profile_url", 
        "created_by_id", "candidate_id"
    ]
    # __indexes__ = []


class GroupAdmins(Model):
    """
    """
    __tablename__ = "group_admins"
    group_id = reference_col("groups", column_kwargs={"primary_key": True})
    admin_id = reference_col("users", column_kwargs={"primary_key": True})
    is_admin = Column(Boolean, default=True)
    group = relationship(
        "Groups", 
        backref=backref("admins")
    )
    admin = relationship(
        "Users", 
        backref=backref("groups_admin")
    )

    __cacheble_fields__ = [
        "group_id", "admin_id", "is_admin"
    ]
    # __indexes__ = []


class GroupMembers(Model):
    """
    """
    __tablename__ = "group_members"
    group_id = reference_col("groups", column_kwargs={"primary_key": True})
    member_id = reference_col("users", column_kwargs={"primary_key": True})
    added_by_id = reference_col("users")
    is_member = Column(Boolean, default=True)
    group = relationship(
        "Groups", 
        backref=backref("members")
    )
    member = relationship(
        "Users", 
        backref=backref("groups"), 
        foreign_keys=[member_id]
    )
    added_by = relationship(
        "Users", 
        backref=backref("group_added_members"), 
        foreign_keys=[added_by_id]
    )

    __cacheble_fields__ = [
        "group_id", "member_id", "added_by_id", "is_member"
    ]
    # __indexes__ = []


class GroupChats(Model):
    """
    """
    __tablename__ = "group_chats"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    message = Column(Text, nullable=False)
    sender_id = reference_col("users")
    reply_to_id = reference_col("group_chats", nullable=True)
    group_id = reference_col("groups")
    group = relationship(
        "Groups", 
        backref=backref("chats")
    )
    sender = relationship(
        "Users", 
        backref=backref("sent_group_chats")
    )
    replies = relationship(
        "GroupChats", 
        backref=backref("reply_to"), 
        remote_side=[id]
    )

    __cacheble_fields__ = [
        "id", "message", "sender_id", "reply_to_id", "group_id"
    ]
    # __indexes__ = []


class ChatThreads(Model):
    """
    """
    __tablename__ = "chat_treads"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    name = Column(String, nullable=False, unique=True)

    @classmethod
    def getThread(cls, user1_id, user2_id):
        """
        """
        return [user1_id, user2_id].sort()
    

class Chats(Model):
    """
    """
    __tablename__ = "chats"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    thread_id = reference_col('chat_threads')
    sender_id = reference_col("users")
    recepient_id = reference_col("users")
    message = Column(Text, nullable=False)
    reply_to_id = reference_col("chats", nullable=True)
    thread = relationship(
        "ChatTreads",
        backref=backref("chats")
    )
    sender = relationship(
        "Users", 
        backref=backref("sent_chats"), 
        foreign_keys=[sender_id]
    )
    recepient = relationship(
        "Users", 
        backref=backref("received_chats"), 
        foreign_keys=[recepient_id]
    )
    replies = relationship(
        "Chats", 
        backref=backref("reply_to"), 
        remote_side=[id]
    )

    __cacheble_fields__ = [
        "id", "sender_id", "recepient_id", 
        "message", "reply_to_id"
    ]
    # __indexes__ = []


class ChatAttachments(Model):
    """
    """
    __tablename__ = "chat_attachments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    chat_id = reference_col("chats")
    path = Column(String, nullable=False, unique=True)
    chat = relationship("Chats", backref=backref("attachments"))


class ContactList(Model):
    """
    """
    __tablename__ = 'contact_list'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    ui_d = Column(String, nullable=False)
    registered_by_id = reference_col("agents", column_kwargs={"index": True})
    contact_name = Column(String, nullable=False)
    phone_number = Column(String, nullable=False, index=True)
    is_mpesa_validated = Column(Boolean, default=False)
    is_valid = Column(Boolean, default=False)
    mpesa_name = Column(String, nullable=True)
    carrier = Column(String, nullable=False, index=True)
    location = Column(String, nullable=True, index=True)
    registered_by = relationship(
        "Agents", 
        backref=backref("contact_list", lazy="dynamic")
    )

    __indexes__ = [
        "registered_by_id", "phone_number", "carrier", "location", 
        "candidate_id", "contact_name", "is_mpesa_validated", 
        "is_valid", "mpesa_name"
    ] 
    # __cache_relations__ = []

    def to_json(self):
        """
        """
        return {
            "id": self.id,
            "u_id": self.ui_d,
            "contact_name": self.contact_name,
            "mpesa_name": self.mpesa_name,
            "phone_number": self.phone_number,
            "is_mpesa_validated": self.is_mpesa_validated,
            "is_valid": self.is_valid,
            "carrier": self.carrier,
            "location": parse_geo_string(self.location),
            "registered_by_id": self.registered_by_id,
            # "candidate_id": self.candidate_id
        }


class Sms(Model):
    """
    """
    __tablename__ = "sms"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    text = Column(String, nullable=False)
    candidate_id = reference_col("candidates", column_kwargs={"index": True})
    sender_id = reference_col("admins", column_kwargs={"index": True})
    candidate = relationship(
        "Candidates", 
        backref=backref("sms")
    )
    sender = relationship(
        "Admins", 
        backref=backref("sent_sms")
    )

    __cacheble_fields__ = [
        "id", "text", "candidate_id", "sender_id"
    ]
    # __indexes__ = []


class SmsRecepients(Model):
    """
    """
    __tablename__ = "sms_recepients"
    sms_id = reference_col("sms", column_kwargs={"primary_key": True})
    contact_id = reference_col("contact_list", column_kwargs={"primary_key": True})
    status_code = Column(Integer, nullable=False)
    status = Column(String, nullable=False)
    cost = Column(Float, nullable=False)
    telco = Column(String, nullable=False)
    message_id = Column(String, unique=True, nullable=False)
    sms = relationship("Sms", backref=backref("recepients"))
    contact = relationship("ContactList", backref=backref("received_sms"))


class Sessions(Model):
    """
    """
    __tablename__ = 'sessions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    flask_session_id = Column(String, nullable=False, unique=True, index=True)
    is_permanent = Column(Boolean, default=False)
    user_id = reference_col('users', nullable=False)
    phone_number_verified = Column(Boolean, default=False)
    email_address_verified = Column(Boolean, default=False)
    logged_out = Column(Boolean, default=True)
    user_agent = Column(JSON, nullable=False)
    last_seen = Column(DateTime, nullable=False, default=datetime.utcnow())
    user = relationship("Users", backref=backref("sessions"))

    __cacheble_fields__ = [
        "id", "flask_session_id", "is_permanent", "user_id", 
        "phone_number_verified", "email_address_verified"
    ]
    # __indexes__ = [] 
    # __cache_relations__ = []
    # __cache_ttl__ = 3600


class History(Model):
    """
    """
    __tablename__ = 'history'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid7)
    session_id = reference_col('sessions', nullable=False)
    visited_url = Column(String, nullable=False)
    activity = Column(String, nullable=False)
    session = relationship('Sessions', backref=backref('history'))

    __cacheble_fields__ = [
        "id", "session_id", "visited_url", "activity"
    ]
    # __indexes__ = [] 
    # __cache_relations__ = []
    