"""Tests de la utilitat html_to_text."""
from utils.html import html_to_text


def test_html_to_text_buida():
    assert html_to_text('') == ''
    assert html_to_text(None) == ''


def test_html_to_text_treu_tags():
    assert html_to_text('<p>Hola <strong>món</strong></p>') == 'Hola món'


def test_html_to_text_paragrafs_doble_salt():
    out = html_to_text('<p>A</p><p>B</p>')
    assert out == 'A\n\nB'


def test_html_to_text_br_salt_simple():
    out = html_to_text('<p>Linia1<br>Linia2</p>')
    assert 'Linia1\nLinia2' in out


def test_html_to_text_llistes():
    out = html_to_text('<ul><li>A</li><li>B</li></ul>')
    assert '• A' in out
    assert '• B' in out


def test_html_to_text_entitats():
    assert html_to_text('&amp; &lt; &gt;') == '& < >'


def test_html_to_text_collapse_salts():
    """No més de 2 salts consecutius."""
    out = html_to_text('<p>A</p><p></p><p></p><p>B</p>')
    assert '\n\n\n' not in out
