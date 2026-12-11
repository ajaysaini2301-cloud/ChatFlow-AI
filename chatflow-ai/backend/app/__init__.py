import logging

from dotenv import load_dotenv
from flask import Flask

load_dotenv()
logging.basicConfig(level=logging.INFO)


def create_app():
    app = Flask(__name__)

    from app.routes.whatsapp_routes import whatsapp_bp
    app.register_blueprint(whatsapp_bp)

    return app