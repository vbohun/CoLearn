from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo

class RegistrationForm(FlaskForm):
    username = StringField("Name", validators=[DataRequired(), Length(max=50)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=100)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Register")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log In")

class CreateAnnouncementForm(FlaskForm):
    title = StringField("Назва оголошення", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField("Опис оголошення", validators=[DataRequired(), Length(max=1000)])
    category = SelectField("Категорія", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Створити оголошення")

