from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from . import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    # Відношення до оголошень (публікує оголошення)
    announcements = db.relationship('Announcement', backref='user', lazy=True)

    # Відношення до відправлених повідомлень
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender_ref', lazy=True)

    # Відношення до отриманих повідомлень
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver_ref',
                                        lazy=True)

    # Відношення до транзакцій (як ініціатор)
    transactions = db.relationship('Transaction', foreign_keys='Transaction.user_id', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'


class Announcement(db.Model):
    __tablename__ = 'announcements'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(2000), nullable=False)
    posted_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Зовнішній ключ на User (хто створив)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    def __repr__(self):
        return f'<Announcement {self.title}>'


class Message(db.Model):
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.String(2000), nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Відношення до користувача-відправника
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages_ref', lazy=True)

    # Відношення до користувача-отримувача
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages_ref', lazy=True)

    def __repr__(self):
        return f'<Message {self.id}>'


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Transaction {self.id}>'
