import os
from flask_sqlalchemy import SQLAlchemy

DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///amcte.db')
# Heroku/Railway legacy prefix fix
if DATABASE_URI.startswith('postgres://'):
    DATABASE_URI = DATABASE_URI.replace('postgres://', 'postgresql://', 1)

db = SQLAlchemy()
