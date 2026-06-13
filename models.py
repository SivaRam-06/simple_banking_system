from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    active = db.Column(db.Boolean, default=True)
    account = db.relationship('BankAccount', backref='user', uselist=False, cascade='all, delete-orphan')
    transactions_sent = db.relationship('Transaction', backref='sender_user', foreign_keys='Transaction.sender_id', lazy='dynamic')
    transactions_received = db.relationship('Transaction', backref='receiver_user', foreign_keys='Transaction.receiver_id', lazy='dynamic')

    def __init__(self, full_name, email, phone, password, account_number):
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.password_hash = generate_password_hash(password)
        self.account_number = account_number

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return str(self.id)

class BankAccount(db.Model):
    __tablename__ = 'accounts'
    account_id = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.String(20), db.ForeignKey('users.account_number'), unique=True, nullable=False)
    balance = db.Column(db.Float, default=0.0)

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError('Deposit amount must be greater than zero.')
        self.balance += amount
        return self.balance

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError('Withdrawal amount must be greater than zero.')
        if amount > self.balance:
            raise ValueError('Insufficient funds.')
        self.balance -= amount
        return self.balance

    def check_balance(self):
        return self.balance

    def transfer_money(self, receiver_account, amount):
        if amount <= 0:
            raise ValueError('Transfer amount must be greater than zero.')
        if amount > self.balance:
            raise ValueError('Insufficient funds for transfer.')
        self.withdraw(amount)
        receiver_account.balance += amount
        return self.balance

class Transaction(db.Model):
    __tablename__ = 'transactions'
    transaction_id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    sender_account = db.Column(db.String(20), nullable=True)
    receiver_account = db.Column(db.String(20), nullable=True)
    type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=False)
    note = db.Column(db.String(255), nullable=True)

    def __init__(self, transaction_type, amount, sender_account=None, receiver_account=None, status='Completed', note=None):
        self.type = transaction_type
        self.amount = amount
        self.sender_account = sender_account
        self.receiver_account = receiver_account
        self.status = status
        self.note = note

class Bank:
    def __init__(self, db_session):
        self.db_session = db_session

    def create_account(self, full_name, email, phone, password):
        account_number = self.generate_account_number()
        new_user = User(full_name, email, phone, password, account_number)
        new_account = BankAccount(account_number=account_number, balance=0.0)
        new_user.account = new_account
        self.db_session.add(new_user)
        self.db_session.add(new_account)
        self.db_session.commit()
        return new_user

    def delete_account(self, user_id):
        user = User.query.get(user_id)
        if user:
            self.db_session.delete(user)
            self.db_session.commit()
            return True
        return False

    def freeze_account(self, user_id):
        user = User.query.get(user_id)
        if user:
            user.active = False
            self.db_session.commit()
            return True
        return False

    def activate_account(self, user_id):
        user = User.query.get(user_id)
        if user:
            user.active = True
            self.db_session.commit()
            return True
        return False

    def get_accounts(self):
        return User.query.all()

    def get_transactions(self):
        return Transaction.query.order_by(Transaction.date.desc()).all()

    def generate_account_number(self):
        last_user = User.query.order_by(User.id.desc()).first()
        if not last_user:
            return 'ACC10000001'
        last_number = int(last_user.account_number.replace('ACC', ''))
        return f'ACC{last_number + 1:08d}'

    def generate_reports(self):
        users = User.query.all()
        transactions = Transaction.query.order_by(Transaction.date.desc()).all()
        report = {
            'total_users': len(users),
            'total_transactions': len(transactions),
            'total_deposits': sum(t.amount for t in transactions if t.type == 'Deposit'),
            'total_withdrawals': sum(t.amount for t in transactions if t.type == 'Withdrawal'),
            'total_transfers': sum(t.amount for t in transactions if t.type == 'Transfer'),
        }
        return report
