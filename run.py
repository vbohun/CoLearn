from app import app
from app import db


# Запуск сервера на локальній машині
if __name__ == '__main__':

    app.run(debug=True)

with app.app_context():
    db.create_all()