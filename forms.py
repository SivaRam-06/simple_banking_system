from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, DecimalField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Regexp

class RegistrationForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=3, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Regexp(r'^[0-9+\-\s]{7,20}$', message='Enter a valid phone number.')])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Create Account')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class DepositForm(FlaskForm):
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01, message='Enter a valid amount.')])
    submit = SubmitField('Deposit')

class WithdrawForm(FlaskForm):
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01, message='Enter a valid amount.')])
    submit = SubmitField('Withdraw')

class TransferForm(FlaskForm):
    receiver_account_number = StringField('Receiver Account Number', validators=[DataRequired(), Length(min=8, max=20)])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01, message='Enter a valid amount.')])
    submit = SubmitField('Transfer')

class UpdateProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=3, max=120)])
    phone = StringField('Phone Number', validators=[DataRequired(), Regexp(r'^[0-9+\-\s]{7,20}$', message='Enter a valid phone number.')])
    submit = SubmitField('Update Profile')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Change Password')

class SearchTransactionForm(FlaskForm):
    query = StringField('Search', validators=[Length(max=120)])
    submit = SubmitField('Search')
