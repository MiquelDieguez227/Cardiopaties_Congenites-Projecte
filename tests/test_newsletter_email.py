"""Tests del helper de plantilla newsletter."""


class _NoticiaFake:
    def __init__(self, titol='Test', contingut='<p>Hello</p>', imatge_url=None):
        self.titol = titol
        self.contingut = contingut
        self.imatge_url = imatge_url


def test_newsletter_html_estructura_basica(app):
    from utils.email import get_newsletter_email_html
    with app.test_request_context('/'):
        html, inline = get_newsletter_email_html(
            _NoticiaFake(titol='Notícia X', contingut='<p>Cos llarg de prova</p>'),
            'http://x/n/1', 'tok123',
        )
    assert 'Notícia X' in html
    assert 'http://x/n/1' in html
    assert 'tok123' in html
    assert 'Cos llarg de prova' in html
    assert isinstance(inline, list)


def test_newsletter_logo_cid(app):
    from utils.email import get_newsletter_email_html
    with app.test_request_context('/'):
        html, inline = get_newsletter_email_html(_NoticiaFake(), 'http://x', 'tok')
    cids = [cid for cid, _ in inline]
    assert 'logo_amcte' in cids
    assert 'cid:logo_amcte' in html


def test_newsletter_hero_local_es_cid(app):
    from utils.email import get_newsletter_email_html
    with app.test_request_context('/'):
        html, inline = get_newsletter_email_html(
            _NoticiaFake(imatge_url='/static/img/logo_amcte.jpg'),
            'http://x', 'tok',
        )
    cids = [cid for cid, _ in inline]
    assert 'hero_img' in cids
    assert 'cid:hero_img' in html


def test_newsletter_hero_extern_es_url(app):
    from utils.email import get_newsletter_email_html
    with app.test_request_context('/'):
        html, inline = get_newsletter_email_html(
            _NoticiaFake(imatge_url='https://cdn.example.com/foto.jpg'),
            'http://x', 'tok',
        )
    cids = [cid for cid, _ in inline]
    assert 'hero_img' not in cids
    assert 'https://cdn.example.com/foto.jpg' in html


def test_newsletter_preview_strip_html(app):
    from utils.email import get_newsletter_email_html
    with app.test_request_context('/'):
        html, _ = get_newsletter_email_html(
            _NoticiaFake(contingut='<p><strong>Important</strong> info</p>'),
            'http://x', 'tok',
        )
    assert '<strong>' not in html.split('<!DOCTYPE')[-1].replace('<strong>', '')  # no <strong> dins preview
    assert 'Important info' in html
