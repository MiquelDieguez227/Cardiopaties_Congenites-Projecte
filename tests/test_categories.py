"""Tests del sistema de categories."""


def test_crear_categoria_via_model(app):
    from models.sql_models import Categoria
    from database.sql import db
    c = Categoria(nom='Recerca')
    db.session.add(c)
    db.session.commit()
    assert Categoria.query.filter_by(nom='Recerca').first() is not None


def test_assignar_categoria_a_noticia(app, admin_user):
    from models.sql_models import Noticia, Categoria
    from database.sql import db
    cat = Categoria(nom='Salut')
    db.session.add(cat)
    db.session.commit()

    n = Noticia(titol='X', contingut='<p>x</p>', usuari_id=admin_user.id, origen='web')
    n.categories = [cat]
    db.session.add(n)
    db.session.commit()

    n_back = Noticia.query.filter_by(titol='X').first()
    assert len(n_back.categories) == 1
    assert n_back.categories[0].nom == 'Salut'


def test_filtre_categoria_homepage(client, app, admin_user):
    from models.sql_models import Noticia, Categoria
    from database.sql import db
    cat_a = Categoria(nom='CatA')
    cat_b = Categoria(nom='CatB')
    db.session.add_all([cat_a, cat_b])
    db.session.commit()

    n_a = Noticia(titol='SoloA', contingut='<p>a</p>', usuari_id=admin_user.id, origen='web', categories=[cat_a])
    n_b = Noticia(titol='SoloB', contingut='<p>b</p>', usuari_id=admin_user.id, origen='web', categories=[cat_b])
    db.session.add_all([n_a, n_b])
    db.session.commit()

    r = client.get('/?cat=CatA')
    body = r.get_data(as_text=True)
    assert 'SoloA' in body
    assert 'SoloB' not in body


def test_api_feed_filtra_per_categoria(client, app, admin_user):
    from models.sql_models import Noticia, Categoria
    from database.sql import db
    cat = Categoria(nom='Esdeveniments')
    db.session.add(cat)
    db.session.commit()
    n = Noticia(titol='Sopar', contingut='<p>x</p>', usuari_id=admin_user.id, origen='web', categories=[cat])
    n2 = Noticia(titol='SenseCat', contingut='<p>x</p>', usuari_id=admin_user.id, origen='web')
    db.session.add_all([n, n2])
    db.session.commit()

    r = client.get('/api/feed?cat=Esdeveniments')
    data = r.get_json()
    titols = [it['titol'] for it in data['items']]
    assert 'Sopar' in titols
    assert 'SenseCat' not in titols
