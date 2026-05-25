"""Tests d'edició de posts d'Instagram al panell admin."""


def _crear_post_ig(app, **overrides):
    from models.sql_models import InstagramPost
    from database.sql import db
    defaults = {
        'ig_id': 'IG_TEST_1',
        'caption': 'Caption original llarg amb descripció completa del post',
        'media_url': 'https://example.com/foto.jpg',
        'permalink': 'https://instagram.com/p/abc',
        'timestamp': '2026-05-11T10:00:00+0000',
        'media_type': 'IMAGE',
        'titol': None,
    }
    defaults.update(overrides)
    with app.app_context():
        p = InstagramPost(**defaults)
        db.session.add(p)
        db.session.commit()
    return defaults['ig_id']


def test_edit_titol_no_sobreescriu_amb_caption(logged_client, app):
    """Bug A: editar titol no ha de mantenir caption antic com a titol."""
    from models.sql_models import InstagramPost
    from database.sql import db
    ig_id = _crear_post_ig(app)

    r = logged_client.post(f'/admin/instagram/editar/{ig_id}', data={
        'titol': 'Nou Títol Editat',
        'caption': 'Caption original llarg amb descripció completa del post',
        'imatge_url': 'https://example.com/foto.jpg',
    }, follow_redirects=False)
    assert r.status_code == 302

    with app.app_context():
        p = db.session.get(InstagramPost, ig_id)
        assert p.titol == 'Nou Títol Editat'
        assert p.caption == 'Caption original llarg amb descripció completa del post'


def test_edit_caption_no_corromp_titol(logged_client, app):
    """Bug A invers: editar només caption no ha de tocar titol."""
    from models.sql_models import InstagramPost
    from database.sql import db
    ig_id = _crear_post_ig(app, titol='Títol Existent')

    r = logged_client.post(f'/admin/instagram/editar/{ig_id}', data={
        'titol': 'Títol Existent',
        'caption': 'Nova descripció diferent',
        'imatge_url': 'https://example.com/foto.jpg',
    }, follow_redirects=False)
    assert r.status_code == 302

    with app.app_context():
        p = db.session.get(InstagramPost, ig_id)
        assert p.titol == 'Títol Existent'
        assert p.caption == 'Nova descripció diferent'


def test_form_edit_no_prefilla_titol_amb_caption(logged_client, app):
    """Bug A: form ha de mostrar titol buit si no n'hi ha, no caption."""
    ig_id = _crear_post_ig(app, titol=None, caption='Caption llarg que no ha de anar al camp titol')

    r = logged_client.get(f'/admin/instagram/editar/{ig_id}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'name="titol"' in html
    assert 'value="Caption llarg que no ha de anar al camp titol"' not in html


def test_feed_public_mostra_titol_si_existeix(client, app):
    """Bug C: /api/feed ha d'usar titol del post IG si està definit."""
    _crear_post_ig(app, titol='Títol Curt Bonic', caption='Caption molt llarg que no s\'hauria de mostrar com a titol perquè ja n\'hi ha un de definit')

    r = client.get('/api/feed')
    assert r.status_code == 200
    data = r.get_json()
    titols = [it['titol'] for it in data['items']]
    assert 'Títol Curt Bonic' in titols


def test_feed_public_fallback_caption_si_no_titol(client, app):
    """Bug C: /api/feed cau a caption si titol és None."""
    _crear_post_ig(app, titol=None, caption='Fallback caption visible')

    r = client.get('/api/feed')
    assert r.status_code == 200
    data = r.get_json()
    titols = [it['titol'] for it in data['items']]
    assert any('Fallback caption visible' in t for t in titols)


def test_dashboard_admin_mostra_titol_editat(logged_client, app):
    """Bug B: dashboard admin mostra titol del post IG si editat."""
    _crear_post_ig(app, titol='TitolDashboardOk', caption='Caption antic no visible')

    r = logged_client.get('/admin/dashboard')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'TitolDashboardOk' in html


def test_banner_ig_a_form_instagram_edit(logged_client, app):
    """Banner taronja amb enllaç al post original ha d'aparèixer a /admin/instagram/editar."""
    ig_id = _crear_post_ig(app, permalink='https://instagram.com/p/UNIC_PERMA_IG')

    r = logged_client.get(f'/admin/instagram/editar/{ig_id}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'solament afecten a la pagina web' in html
    assert 'post instagram' in html
    assert 'https://instagram.com/p/UNIC_PERMA_IG' in html


def test_banner_ig_a_form_editar_noticia_si_vinculada(logged_client, app):
    """Banner ha d'aparèixer a /admin/noticies/editar/<id> si noticia té link IG."""
    from models.sql_models import Noticia, NoticiaInstagramLink, Usuari
    from database.sql import db

    with app.app_context():
        autor = Usuari.query.filter_by(username='testadmin').first()
        n = Noticia(titol='Notícia vinculada', contingut='<p>x</p>',
                    usuari_id=autor.id, origen='web')
        db.session.add(n)
        db.session.commit()
        link = NoticiaInstagramLink(noticia_id=n.id, ig_media_id='IG999',
                                    permalink='https://instagram.com/p/NOTICIA_LINK')
        db.session.add(link)
        db.session.commit()
        nid = n.id

    r = logged_client.get(f'/admin/noticies/editar/{nid}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'solament afecten a la pagina web' in html
    assert 'post instagram' in html
    assert 'https://instagram.com/p/NOTICIA_LINK' in html


def test_banner_ig_no_apareix_si_noticia_sense_link(logged_client, app):
    """Banner NO ha d'aparèixer si noticia no té link IG."""
    from models.sql_models import Noticia, Usuari
    from database.sql import db

    with app.app_context():
        autor = Usuari.query.filter_by(username='testadmin').first()
        n = Noticia(titol='Notícia sola', contingut='<p>x</p>',
                    usuari_id=autor.id, origen='web')
        db.session.add(n)
        db.session.commit()
        nid = n.id

    r = logged_client.get(f'/admin/noticies/editar/{nid}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'solament afecten a la pagina web' not in html
