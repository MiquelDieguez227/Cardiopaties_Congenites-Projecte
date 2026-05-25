"""Fixtures compartides per tots els tests."""
import os
os.environ['TESTING'] = '1'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ.setdefault('SECRET_KEY', 'test-secret')
os.environ.setdefault('META_APP_TOKEN', 'fake-token')

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture
def app():
    from app import app as flask_app
    from database.sql import db

    flask_app.config['TESTING'] = True
    flask_app.config['WTF_CSRF_ENABLED'] = False
    flask_app.config['RATELIMIT_ENABLED'] = False
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    from utils.extensions import limiter
    limiter.enabled = False

    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        try:
            from dao import categoria_dao
            categoria_dao.invalidate_cache()
        except Exception:
            pass
        try:
            from routes.public import invalidate_feed_cache
            invalidate_feed_cache()
        except Exception:
            pass
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_user(app):
    """Crea un usuari admin de proves."""
    from models.sql_models import Usuari
    from database.sql import db
    user = Usuari(
        username='testadmin',
        email='test@test.com',
        password_hash=generate_password_hash('Test1234'),
        role='admin',
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def logged_client(client, admin_user):
    """Client amb sessió oberta."""
    client.post('/admin/', data={'username': 'testadmin', 'password': 'Test1234'},
                follow_redirects=False)
    return client
