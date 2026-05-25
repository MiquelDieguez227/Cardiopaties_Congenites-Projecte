"""Tests de l'endpoint AJAX /admin/categories/nova."""


def test_categoria_ajax_requereix_auth(client):
    r = client.post('/admin/categories/nova', data={'nom': 'X'})
    assert r.status_code == 401


def test_categoria_ajax_crea(logged_client, app):
    from models.sql_models import Categoria
    r = logged_client.post('/admin/categories/nova', data={'nom': 'Recerca'})
    assert r.status_code == 200
    j = r.get_json()
    assert j['nom'] == 'Recerca'
    assert j['existia'] is False
    with app.app_context():
        assert Categoria.query.filter_by(nom='Recerca').first() is not None


def test_categoria_ajax_nom_buit(logged_client):
    r = logged_client.post('/admin/categories/nova', data={'nom': '  '})
    assert r.status_code == 400
    assert 'buit' in r.get_json()['error'].lower()


def test_categoria_ajax_duplicat_case_insensitive(logged_client, app):
    from models.sql_models import Categoria
    from database.sql import db
    with app.app_context():
        db.session.add(Categoria(nom='Salut'))
        db.session.commit()

    r = logged_client.post('/admin/categories/nova', data={'nom': 'SALUT'})
    assert r.status_code == 200
    j = r.get_json()
    assert j['existia'] is True
    assert j['nom'] == 'Salut'

    with app.app_context():
        assert Categoria.query.filter(Categoria.nom.ilike('salut')).count() == 1


def test_categoria_ajax_massa_llarg(logged_client):
    r = logged_client.post('/admin/categories/nova', data={'nom': 'x' * 60})
    assert r.status_code == 400
