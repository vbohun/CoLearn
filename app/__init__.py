from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
#from app import models


app = Flask(__name__)
app.config['SECRET_KEY'] = 'c39Mbd0eVils1CQBTIWkm7ZaZikjnx0t'
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://colearn_user:c39Mbd0eVils1CQBTIWkm7ZaZikjnx0t@dpg-cu8labjqf0us73d3oeg0-a.frankfurt-postgres.render.com/colearn'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
from . import models

migrate = Migrate(app, db)
csrf = CSRFProtect(app)

with app.app_context():  # Тепер створення таблиць буде в контексті додатку
    db.create_all()


from app import routes  # Імпортуємо маршрути
