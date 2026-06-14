from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
import os
from dotenv import load_dotenv
load_dotenv()

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message_category = 'info'

    # Remova AQUI o bloco `with app.app_context():` e tudo dentro dele.
    # O banco de dados e o usuário master serão criados manualmente.

    from app.routes import main as main_blueprint
    app.register_blueprint(main_blueprint)

    return app

app = create_app()