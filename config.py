import os
from urllib.parse import quote_plus # Importe esta função

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "uma_chave_secreta_muito_segura_e_dificil_de_adivinhar"

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")

    if not SQLALCHEMY_DATABASE_URI:
        DB_HOST = os.environ.get("HOST", "localhost")
        DB_USER = os.environ.get("USER", "postgres")
        # CODIFICAR A SENHA AQUI
        DB_PASSWORD = quote_plus(os.environ.get("PASSWORD", "")) # Use quote_plus para escapar caracteres especiais
        DB_NAME = os.environ.get("DATABASE", "rpa")
        DB_PORT = os.environ.get("PORT_DB", "5432")

        SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False