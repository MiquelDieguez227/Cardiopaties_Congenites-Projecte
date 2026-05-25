"""Tests de les rutes d'administració."""


def test_admin_login_pagina_obre(client):
    r = client.get('/admin/')
    assert r.status_code == 200
    assert b'username' in r.data.lower() or b'usuari' in r.data.lower()


def test_admin_login_credencials_invalides(client):
    r = client.post('/admin/', data={'username': 'noexist', 'password': 'wrong'},
                    follow_redirects=True)
    assert r.status_code == 200
    assert 'incorrectes' in r.get_data(as_text=True).lower()


def test_admin_login_correcte_redirigeix(client, admin_user):
    r = client.post('/admin/', data={'username': 'testadmin', 'password': 'Test1234'},
                    follow_redirects=False)
    assert r.status_code == 302
    assert '/admin/dashboard' in r.location


def test_dashboard_requereix_login(client):
    r = client.get('/admin/dashboard', follow_redirects=False)
    assert r.status_code == 302
    assert '/admin' in r.location


def test_dashboard_amb_login(logged_client):
    r = logged_client.get('/admin/dashboard')
    assert r.status_code == 200


def test_logout(logged_client):
    r = logged_client.get('/admin/logout', follow_redirects=False)
    assert r.status_code == 302
    r2 = logged_client.get('/admin/dashboard', follow_redirects=False)
    assert r2.status_code == 302  # ja no autenticat


def test_crear_noticia(logged_client, app):
    from models.sql_models import Noticia
    r = logged_client.post('/admin/noticies/nova', data={
        'titol': 'Notícia de test',
        'contingut': '<p>Contingut test</p>',
        'text_align': 'left',
    }, follow_redirects=False)
    assert r.status_code == 302
    with app.app_context():
        assert Noticia.query.filter_by(titol='Notícia de test').first() is not None
