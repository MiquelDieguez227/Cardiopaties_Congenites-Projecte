"""Tests de l'associació InstagramPost ↔ Categoria."""


def _crear_post_amb_categories(app, ig_id='IG_C1', cats=None):
    from models.sql_models import InstagramPost, Categoria
    from database.sql import db
    with app.app_context():
        p = InstagramPost(
            ig_id=ig_id,
            caption='Caption test',
            media_url='https://x/y.jpg',
            permalink='https://instagram.com/p/x',
            timestamp='2026-05-11T10:00:00+0000',
            media_type='IMAGE',
        )
        if cats:
            for nom in cats:
                c = Categoria.query.filter_by(nom=nom).first()
                if not c:
                    c = Categoria(nom=nom)
                    db.session.add(c)
                    db.session.flush()
                p.categories.append(c)
        db.session.add(p)
        db.session.commit()
    return ig_id


def test_assignar_categories_a_post_ig(logged_client, app):
    from models.sql_models import InstagramPost, Categoria
    from database.sql import db
    ig_id = _crear_post_amb_categories(app)
    with app.app_context():
        c1 = Categoria(nom='Esdeveniments')
        c2 = Categoria(nom='Solidaritat')
        db.session.add_all([c1, c2])
        db.session.commit()
        cid1, cid2 = c1.id, c2.id

    r = logged_client.post(f'/admin/instagram/editar/{ig_id}', data={
        'titol': 'T', 'caption': 'C',
        'imatge_url': 'https://x/y.jpg',
        'categories': [str(cid1), str(cid2)],
    }, follow_redirects=False)
    assert r.status_code == 302

    with app.app_context():
        p = db.session.get(InstagramPost, ig_id)
        noms = sorted(c.nom for c in p.categories)
        assert noms == ['Esdeveniments', 'Solidaritat']


def test_treure_categories_post_ig(logged_client, app):
    from models.sql_models import InstagramPost
    from database.sql import db
    ig_id = _crear_post_amb_categories(app, cats=['Salut'])

    r = logged_client.post(f'/admin/instagram/editar/{ig_id}', data={
        'titol': 'T', 'caption': 'C', 'imatge_url': 'https://x/y.jpg',
        # cap categoria
    }, follow_redirects=False)
    assert r.status_code == 302

    with app.app_context():
        p = db.session.get(InstagramPost, ig_id)
        assert p.categories == []


def test_feed_filtre_inclou_post_ig_amb_categoria(client, app):
    _crear_post_amb_categories(app, ig_id='IG_FILT1', cats=['Recerca'])
    _crear_post_amb_categories(app, ig_id='IG_FILT2', cats=[])

    r = client.get('/api/feed?cat=Recerca')
    assert r.status_code == 200
    j = r.get_json()
    titols = [it.get('titol') for it in j['items']]
    assert any('Caption test' in (t or '') for t in titols)
    assert j['total'] == 1


def test_feed_sense_filtre_mostra_tots_els_ig(client, app):
    _crear_post_amb_categories(app, ig_id='IG_ALL1', cats=['Salut'])
    _crear_post_amb_categories(app, ig_id='IG_ALL2', cats=[])

    r = client.get('/api/feed')
    assert r.status_code == 200
    j = r.get_json()
    assert j['total'] == 2


def test_sync_no_esborra_categories_ig(app):
    """Sync actualitza camps però NO toca M:N categories."""
    from models.sql_models import InstagramPost
    from database.sql import db
    from services.instagram import update_instagram_post
    ig_id = _crear_post_amb_categories(app, ig_id='IG_SYNC', cats=['Salut'])

    update_instagram_post(ig_id, {'caption': 'Caption nou despres sync'})

    with app.app_context():
        p = db.session.get(InstagramPost, ig_id)
        assert p.caption == 'Caption nou despres sync'
        assert [c.nom for c in p.categories] == ['Salut']


def test_form_ig_edit_mostra_chips_i_marcades(logged_client, app):
    ig_id = _crear_post_amb_categories(app, ig_id='IG_FORM', cats=['Esdeveniments'])

    r = logged_client.get(f'/admin/instagram/editar/{ig_id}')
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert 'Esdeveniments' in html
    assert 'btn-nova-cat' in html
    assert 'name="categories"' in html
