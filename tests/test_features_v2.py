"""Tests de les noves features (fase 1-4)."""


def test_healthcheck(client):
    r = client.get('/health')
    assert r.status_code == 200
    j = r.get_json()
    assert j['status'] == 'ok'
    assert j['db'] == 'ok'


def test_robots_txt(client):
    r = client.get('/robots.txt')
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'Disallow: /admin' in body
    assert 'Sitemap:' in body


def test_sitemap_xml(client, app):
    from models.sql_models import Noticia, Usuari
    from database.sql import db
    from werkzeug.security import generate_password_hash
    with app.app_context():
        u = Usuari(username='sm', email='sm@x.x',
                   password_hash=generate_password_hash('x'), role='admin')
        db.session.add(u)
        db.session.commit()
        n = Noticia(titol='Sitemap test', contingut='<p>x</p>',
                    usuari_id=u.id, origen='web')
        db.session.add(n)
        db.session.commit()
        nid = n.id

    r = client.get('/sitemap.xml')
    assert r.status_code == 200
    assert r.mimetype == 'application/xml'
    body = r.get_data(as_text=True)
    assert '<urlset' in body
    assert f'/noticia/{nid}' in body


def test_export_socis_csv_requereix_login(client):
    r = client.get('/admin/export/socis.csv', follow_redirects=False)
    assert r.status_code == 302


def test_export_socis_csv_ok(logged_client, app):
    from models.sql_models import Soci
    from database.sql import db
    from datetime import date
    with app.app_context():
        s = Soci(nif='12345678Z', nom='Test', primer_cognom='C1', segon_cognom='C2',
                 email='t@t.t', telefon='+34 600', quota_anual=30.0,
                 tipus_pagament='transferencia', data_alta=date(2026, 1, 1))
        db.session.add(s)
        db.session.commit()

    r = logged_client.get('/admin/export/socis.csv')
    assert r.status_code == 200
    assert 'text/csv' in r.mimetype
    body = r.get_data(as_text=True)
    assert '12345678Z' in body
    assert 'Test' in body
    assert 'attachment' in r.headers.get('Content-Disposition', '')


def test_export_donacions_csv_ok(logged_client, app):
    from models.sql_models import Donacio
    from database.sql import db
    from datetime import date
    with app.app_context():
        d = Donacio(import_=50.0, data=date(2026, 2, 1), metode_pagament='paypal',
                    nom_donant='Donant X', email_donant='d@d.d')
        db.session.add(d)
        db.session.commit()

    r = logged_client.get('/admin/export/donacions.csv')
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'Donant X' in body
    assert '50.0' in body


def test_export_visites_csv_ok(logged_client, app):
    from models.sql_models import Noticia, Usuari, VisitaNoticia
    from database.sql import db
    from werkzeug.security import generate_password_hash
    with app.app_context():
        u = Usuari(username='vu', email='vu@x.x',
                   password_hash=generate_password_hash('x'), role='admin')
        db.session.add(u)
        db.session.commit()
        n = Noticia(titol='VistaTest', contingut='<p>x</p>',
                    usuari_id=u.id, origen='web')
        db.session.add(n)
        db.session.commit()
        db.session.add(VisitaNoticia(noticia_id=n.id, comptador=7))
        db.session.commit()

    r = logged_client.get('/admin/export/visites.csv')
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert 'VistaTest' in body
    assert '7' in body


def test_visita_log_es_crea_al_visitar_noticia(client, app):
    from models.sql_models import Noticia, Usuari, VisitaLog
    from database.sql import db
    from werkzeug.security import generate_password_hash
    with app.app_context():
        u = Usuari(username='vl', email='vl@x.x',
                   password_hash=generate_password_hash('x'), role='admin')
        db.session.add(u)
        db.session.commit()
        n = Noticia(titol='LogTest', contingut='<p>x</p>',
                    usuari_id=u.id, origen='web')
        db.session.add(n)
        db.session.commit()
        nid = n.id

    r = client.get(f'/noticia/{nid}')
    assert r.status_code == 200
    with app.app_context():
        logs = VisitaLog.query.filter_by(target_type='noticia', target_id=str(nid)).all()
        assert len(logs) == 1


def test_optimize_image_rebutja_fitxer_invalid(app, tmp_path):
    from utils.images import optimize_image
    fake = tmp_path / 'fake.jpg'
    fake.write_bytes(b'not an image at all')
    with app.app_context():
        res = optimize_image(str(fake))
    assert res is None
    assert not fake.exists()


def test_optimize_image_acceptat(app, tmp_path):
    from utils.images import optimize_image
    from PIL import Image
    img_path = tmp_path / 'real.png'
    Image.new('RGB', (100, 100), color='red').save(str(img_path))
    with app.app_context():
        res = optimize_image(str(img_path))
    assert res is not None
    assert res.endswith('.jpg')
