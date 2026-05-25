"""
Crea totes les taules a la base de dades configurada per DATABASE_URL.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from dotenv import load_dotenv
load_dotenv()

from app import app, db

with app.app_context():
    db.create_all()
    print("Taules creades correctament.")
    print(f"BD: {app.config['SQLALCHEMY_DATABASE_URI']}")
