"""Tests bàsics dels models SQLAlchemy."""


def test_crear_usuari(app):
    from models.sql_models import Usuari
    from database.sql import db
    u = Usuari(username='x', email='x@x.com', password_hash='hash', role='admin')
    db.session.add(u)
    db.session.commit()
    assert Usuari.query.filter_by(username='x').first().email == 'x@x.com'


def test_subscripcio_unique_email(app):
    from models.sql_models import Subscripcio
    from database.sql import db
    s1 = Subscripcio(email='x@x.com', token='t1')
    db.session.add(s1)
    db.session.commit()
    assert Subscripcio.query.filter_by(email='x@x.com').first() is not None


def test_visita_noticia_increment(app, admin_user):
    from models.sql_models import VisitaNoticia, Noticia
    from database.sql import db
    n = Noticia(titol='V', contingut='<p>x</p>', usuari_id=admin_user.id, origen='web')
    db.session.add(n)
    db.session.commit()

    v = VisitaNoticia(noticia_id=n.id, comptador=5)
    db.session.add(v)
    db.session.commit()

    v_back = db.session.get(VisitaNoticia, n.id)
    assert v_back.comptador == 5
