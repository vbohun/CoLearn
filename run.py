from app import app,  socketio
from flask_migrate import upgrade


if __name__ == '__main__':
      with app.app_context():
        upgrade()
socketio.run(app, debug=True)

