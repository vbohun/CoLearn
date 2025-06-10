from datetime import datetime, UTC,  timedelta
from flask_login import UserMixin
from app import  login_manager
from . import db

DEFAULT_PROFILE_PIC = "https://res.cloudinary.com/dbmj1gkjv/image/upload/v1745330667/xs5jiqhh1ajj6zk5znxd.jpg"

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    profile_picture = db.Column(db.String(255), nullable=True, default=DEFAULT_PROFILE_PIC)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC))
    bio = db.Column(db.String(500), nullable=True)
    role = db.Column(db.String(50), nullable=True, default='user')


    announcements = db.relationship('Announcement', backref='user', lazy=True)
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy=True)
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy=True)
    admin_actions = db.relationship('AdminAction', backref='admin', lazy=True)

    def __init__(self, username, email, password_hash, profile_picture=None, role='user'):
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.profile_picture = profile_picture or DEFAULT_PROFILE_PIC
        self.role = role

    def get_id(self):
        return str(self.id)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    announcements = db.relationship('Announcement', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'


class Announcement(db.Model):
    __tablename__ = 'announcements'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

    def __repr__(self):
        return f'<Announcement {self.title}>'


class Message(db.Model):
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.String(2000), nullable=False)
    sent_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

    def __repr__(self):
        return f'<Message {self.id}>'
    def is_online(self):
        """Перевіряє, чи користувач онлайн (активний протягом останніх 5 хвилин)"""
        from app import socketio
        if hasattr(socketio, 'online_users'):
            last_seen = socketio.online_users.get(self.id)
            if last_seen:
                return (datetime.now() - last_seen) < timedelta(minutes=5)
        return False

class AdminAction(db.Model):
    __tablename__ = 'admin_actions'

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    performed_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

    def __repr__(self):
        return f'<AdminAction {self.id} by {self.admin_id}>'
