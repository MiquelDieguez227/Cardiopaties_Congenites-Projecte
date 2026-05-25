"""
Crea l'usuari administrador inicial a la base de dades.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from dotenv import load_dotenv
load_dotenv()

USERNAME = os.getenv("SUPERADMIN_USERNAME", "Miquel Dieguez")
EMAIL = os.getenv("SUPERADMIN_EMAIL", "miqueldieguez@iesebre.com")
PASSWORD = os.getenv("SUPERADMIN_PASSWORD")

if not PASSWORD:
    print("Error: defineix SUPERADMIN_PASSWORD al fitxer .env.", file=sys.stderr)
    sys.exit(1)

from werkzeug.security import generate_password_hash
from app import app, db
from models.sql_models import Usuari

with app.app_context():
    db.create_all()

    if Usuari.query.filter_by(email=EMAIL).first():
        print(f"L'usuari {EMAIL} ja existeix.")
        sys.exit(0)

    admin = Usuari(
        username=USERNAME,
        email=EMAIL,
        password_hash=generate_password_hash(PASSWORD),
        role='admin',
    )
    db.session.add(admin)
    db.session.commit()
    print(f"Usuari administrador creat: {USERNAME} ({EMAIL})")
    print("Contrasenya guardada com a hash segur.")
