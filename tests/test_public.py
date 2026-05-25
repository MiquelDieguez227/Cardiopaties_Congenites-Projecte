"""Tests de les rutes públiques."""


def test_homepage(client):
    r = client.get('/')
    assert r.status_code == 200
    assert b'AMCTE' in r.data


def test_homepage_filtre_categoria_inexistent(client):
    r = client.get('/?cat=NoExisteix')
    assert r.status_code == 200


def test_api_feed_retorna_json(client):
    r = client.get('/api/feed')
    assert r.status_code == 200
    assert r.is_json
    data = r.get_json()
    assert 'items' in data
    assert 'total' in data
    assert 'has_more' in data


def test_noticia_inexistent_404(client):
    r = client.get('/noticia/99999')
    assert r.status_code == 404


def test_fes_te_soci_pagina_obre(client):
    r = client.get('/fes-te-soci')
    assert r.status_code == 200


def test_contacte_pagina_obre(client):
    r = client.get('/contacte')
    assert r.status_code == 200


def test_noticies_redirigeix_a_index(client):
    r = client.get('/noticies', follow_redirects=False)
    assert r.status_code == 302
