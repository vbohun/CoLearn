import os
import cloudinary
import cloudinary.uploader
from flask import Flask
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect


app = Flask(__name__)
app.config['SESSION_COOKIE_NAME'] = 'session'
app.secret_key = 'c39Mbd0eVils1CQBTIWkm7ZaZikjnx0t'  # замініть на унікальний секретний ключ
app.config['SECRET_KEY'] = 'c39Mbd0eVils1CQBTIWkm7ZaZikjnx0t'
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://colearn_user:c39Mbd0eVils1CQBTIWkm7ZaZikjnx0t@dpg-cu8labjqf0us73d3oeg0-a.frankfurt-postgres.render.com/colearn'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
csrf = CSRFProtect(app)

cloudinary.config(
    cloud_name='dbmj1gkjv',
    api_key='434221621616217',
    api_secret='ngCHdKI3TWH32-Er-_PqDOI86Dk',
    secure=True
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()

login_manager = LoginManager()
db = SQLAlchemy(app)
migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access this page."

from app import routes, models

