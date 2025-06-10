from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask_socketio import SocketIO
from flask_login import LoginManager
import cloudinary

app = Flask(__name__)


app.config['SECRET_KEY'] = '49rKchokfG2eOX58Gr2VsaJsQvUWwX5b'
app.config['SESSION_COOKIE_NAME'] = 'session'
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://colearn_relx_user:LUnYITqeCdriPiJfhjSPUixim4y2x1JQ@dpg-d13ug2mmcj7s738fdjbg-a.frankfurt-postgres.render.com/colearn_relx'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)
csrf = CSRFProtect(app)
socketio = SocketIO(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access this page."

cloudinary.config(
    cloud_name='dbmj1gkjv',
    api_key='434221621616217',
    api_secret='ngCHdKI3TWH32-Er-_PqDOI86Dk',
    secure=True
)

from app import routes, models
