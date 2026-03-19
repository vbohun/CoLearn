import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask_socketio import SocketIO
from flask_login import LoginManager
import cloudinary
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# конфіг
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SESSION_COOKIE_NAME'] = 'session'
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ініціалізація розширень
db = SQLAlchemy(app)
migrate = Migrate(app, db)
csrf = CSRFProtect(app)
socketio = SocketIO(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"

# cloudinary
cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET'),
    secure=True
)

# імпорт routes і models (ВАЖЛИВО)
from app import routes, models