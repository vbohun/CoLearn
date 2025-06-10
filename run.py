from app import app,  socketio
from flask_migrate import upgrade


if __name__ == '__main__':
  socketio.run(app, debug=True)

