import os
from datetime import datetime
from io import BytesIO
from flask import Flask, render_template, redirect, url_for, flash, request, send_file, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from models import db, User, BankAccount, Transaction, Bank
from forms import RegistrationForm, LoginForm, DepositForm, WithdrawForm, TransferForm, UpdateProfileForm, ChangePasswordForm, SearchTransactionForm

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'supersecurebankingkey')
database_path = os.path.join(app.root_path, 'database')
os.makedirs(database_path, exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(database_path, 'banking.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'

with app.app_context():
    db.create_all()
    bank = Bank(db.session)
    if not User.query.filter_by(email='admin@smartbank.com').first():
        admin_user = User(
            full_name='Admin User',
            email='admin@smartbank.com',
            phone='0000000000',
            password='AdminPass123!',
            account_number='ACC00000000'
        )
        admin_account = BankAccount(account_number=admin_user.account_number, balance=0.0)
        admin_user.account = admin_account
        db.session.add(admin_user)
        db.session.add(admin_account)
        db.session.commit()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data.lower()).first()
        if existing_user:
            flash('Email is already registered.', 'danger')
            return redirect(url_for('register'))
        new_user = bank.create_account(
            full_name=form.full_name.data,
            email=form.email.data.lower(),
            phone=form.phone.data,
            password=form.password.data
        )
        flash('Your account was created successfully. Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            if not user.active:
                flash('This account is currently frozen. Contact support.', 'danger')
                return redirect(url_for('login'))
            login_user(user)
            flash('Welcome back, {}!'.format(user.full_name.split(' ')[0]), 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    account = current_user.account
    user_transactions = Transaction.query.filter((Transaction.sender_account == current_user.account_number) | (Transaction.receiver_account == current_user.account_number)).order_by(Transaction.date.desc()).all()
    transactions = user_transactions[:5]
    total_deposits = sum(t.amount for t in user_transactions if t.type == 'Deposit')
    total_withdrawals = sum(t.amount for t in user_transactions if t.type == 'Withdrawal')
    total_transactions = len(user_transactions)
    recent_transactions = user_transactions[-6:]
    chart_data = {
        'deposits': [t.amount for t in recent_transactions if t.type == 'Deposit'],
        'withdrawals': [t.amount for t in recent_transactions if t.type == 'Withdrawal'],
        'labels': [transaction.date.strftime('%b %d') for transaction in recent_transactions]
    }
    return render_template('dashboard.html', account=account, transactions=transactions,
                           total_deposits=total_deposits,
                           total_withdrawals=total_withdrawals,
                           total_transactions=total_transactions,
                           chart_data=chart_data)

@app.route('/deposit', methods=['GET', 'POST'])
@login_required
def deposit():
    form = DepositForm()
    if form.validate_on_submit():
        amount = float(form.amount.data)
        try:
            current_user.account.deposit(amount)
            transaction = Transaction('Deposit', amount, sender_account=current_user.account_number, receiver_account=current_user.account_number, status='Completed', note='Deposit to own account')
            transaction.sender_id = current_user.id
            transaction.receiver_id = current_user.id
            db.session.add(transaction)
            db.session.commit()
            flash('Deposit successful! Your balance is updated.', 'success')
            return redirect(url_for('dashboard'))
        except ValueError as err:
            flash(str(err), 'danger')
    return render_template('deposit.html', form=form, balance=current_user.account.balance)

@app.route('/withdraw', methods=['GET', 'POST'])
@login_required
def withdraw():
    form = WithdrawForm()
    if form.validate_on_submit():
        amount = float(form.amount.data)
        try:
            current_user.account.withdraw(amount)
            transaction = Transaction('Withdrawal', amount, sender_account=current_user.account_number, receiver_account=current_user.account_number, status='Completed', note='Withdrawal from own account')
            transaction.sender_id = current_user.id
            transaction.receiver_id = current_user.id
            db.session.add(transaction)
            db.session.commit()
            flash('Withdrawal successful! Your balance is updated.', 'success')
            return redirect(url_for('dashboard'))
        except ValueError as err:
            flash(str(err), 'danger')
    return render_template('withdraw.html', form=form, balance=current_user.account.balance)

@app.route('/transfer', methods=['GET', 'POST'])
@login_required
def transfer():
    form = TransferForm()
    if form.validate_on_submit():
        amount = float(form.amount.data)
        receiver_number = form.receiver_account_number.data.strip()
        receiver_user = User.query.filter_by(account_number=receiver_number).first()
        if not receiver_user:
            flash('Receiver account not found.', 'danger')
            return redirect(url_for('transfer'))
        if receiver_user.account_number == current_user.account_number:
            flash('Cannot transfer to the same account.', 'danger')
            return redirect(url_for('transfer'))
        try:
            current_user.account.transfer_money(receiver_user.account, amount)
            transaction = Transaction('Transfer', amount, sender_account=current_user.account_number, receiver_account=receiver_user.account_number, status='Completed', note=f'Transfer to {receiver_user.full_name}')
            transaction.sender_id = current_user.id
            transaction.receiver_id = receiver_user.id
            db.session.add(transaction)
            db.session.commit()
            flash('Transfer completed successfully.', 'success')
            return redirect(url_for('dashboard'))
        except ValueError as err:
            flash(str(err), 'danger')
    return render_template('transfer.html', form=form, balance=current_user.account.balance)

@app.route('/transactions', methods=['GET', 'POST'])
@login_required
def transactions():
    form = SearchTransactionForm()
    query = request.args.get('query', '')
    transaction_query = Transaction.query.filter((Transaction.sender_account == current_user.account_number) | (Transaction.receiver_account == current_user.account_number))
    if query:
        transaction_query = transaction_query.filter(
            (Transaction.type.ilike(f'%{query}%')) |
            (Transaction.sender_account.ilike(f'%{query}%')) |
            (Transaction.receiver_account.ilike(f'%{query}%'))
        )
    filtered_transactions = transaction_query.order_by(Transaction.date.desc()).all()
    return render_template('transactions.html', transactions=filtered_transactions, form=form, query=query)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    profile_form = UpdateProfileForm(obj=current_user)
    password_form = ChangePasswordForm()
    if request.method == 'POST':
        if profile_form.submit.data and profile_form.validate_on_submit():
            current_user.full_name = profile_form.full_name.data
            current_user.phone = profile_form.phone.data
            db.session.commit()
            flash('Profile updated successfully.', 'success')
            return redirect(url_for('profile'))
        if password_form.submit.data and password_form.validate_on_submit():
            if not current_user.check_password(password_form.current_password.data):
                flash('Current password is incorrect.', 'danger')
            else:
                current_user.password_hash = generate_password_hash(password_form.new_password.data)
                db.session.commit()
                flash('Password changed successfully.', 'success')
                return redirect(url_for('profile'))
    return render_template('profile.html', profile_form=profile_form, password_form=password_form, balance=current_user.account.balance)

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.email != 'admin@smartbank.com':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    users = User.query.all()
    transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    return render_template('admin_dashboard.html', users=users, transactions=transactions)

@app.route('/admin/delete/<int:user_id>')
@login_required
def admin_delete(user_id):
    if current_user.email != 'admin@smartbank.com':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    if bank.delete_account(user_id):
        flash('User removed successfully.', 'success')
    else:
        flash('User not found.', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/freeze/<int:user_id>')
@login_required
def admin_freeze(user_id):
    if current_user.email != 'admin@smartbank.com':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    if bank.freeze_account(user_id):
        flash('Account frozen successfully.', 'success')
    else:
        flash('User not found.', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/activate/<int:user_id>')
@login_required
def admin_activate(user_id):
    if current_user.email != 'admin@smartbank.com':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    if bank.activate_account(user_id):
        flash('Account activated successfully.', 'success')
    else:
        flash('User not found.', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/export/csv')
@login_required
def export_csv():
    transactions = Transaction.query.filter((Transaction.sender_account == current_user.account_number) | (Transaction.receiver_account == current_user.account_number)).order_by(Transaction.date.desc()).all()
    csv_lines = ['Transaction ID,Type,Amount,Date,Sender,Receiver,Status,Note']
    for txn in transactions:
        csv_lines.append(f'{txn.transaction_id},{txn.type},{txn.amount:.2f},{txn.date},{txn.sender_account},{txn.receiver_account},{txn.status},{txn.note or ""}')
    csv_data = '\n'.join(csv_lines)
    return send_file(BytesIO(csv_data.encode('utf-8')), mimetype='text/csv', as_attachment=True, download_name='transactions.csv')

@app.route('/export/pdf')
@login_required
def export_pdf():
    transactions = Transaction.query.filter((Transaction.sender_account == current_user.account_number) | (Transaction.receiver_account == current_user.account_number)).order_by(Transaction.date.desc()).all()
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle('Transaction History')
    pdf.drawString(50, 750, f'Transaction History for {current_user.full_name}')
    y = 720
    for txn in transactions:
        pdf.drawString(50, y, f'{txn.date.strftime("%Y-%m-%d %H:%M")}: {txn.type} - ${txn.amount:.2f} - {txn.status}')
        y -= 20
        if y < 50:
            pdf.showPage()
            y = 750
    pdf.save()
    buffer.seek(0)
    return send_file(buffer, mimetype='application/pdf', as_attachment=True, download_name='transactions.pdf')

if __name__ == '__main__':
    app.run(debug=True)
