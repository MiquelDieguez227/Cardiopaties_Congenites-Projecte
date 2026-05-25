"""Tests del formulari de contacte."""


def test_contacte_get_pagina(client):
    r = client.get('/contacte')
    assert r.status_code == 200


def test_contacte_post_camps_obligatoris(client):
    r = client.post('/contacte', data={'nom': '', 'email': '', 'missatge': ''},
                    follow_redirects=True)
    assert r.status_code == 200
    assert 'omple' in r.get_data(as_text=True).lower()


def test_contacte_envia_dos_emails(client, app):
    from utils.extensions import mail
    app.config['CONTACT_RECIPIENT'] = 'admin@amcte.test'
    with mail.record_messages() as outbox:
        r = client.post('/contacte', data={
            'nom': 'Joan Test',
            'email': 'joan@example.com',
            'assumpte': 'Consulta',
            'missatge': 'Hola, vull info',
        }, follow_redirects=False)
        assert r.status_code == 302
        assert len(outbox) == 2

        confirmacio = [m for m in outbox if 'joan@example.com' in m.recipients][0]
        intern = [m for m in outbox if 'admin@amcte.test' in m.recipients][0]

        assert 'Rebut: Consulta' in confirmacio.subject
        assert '[Contacte web]' in intern.subject
        assert 'Joan Test' in intern.html
        assert 'joan@example.com' in intern.html


def test_contacte_sense_recipient_nomes_envia_confirmacio(client, app):
    from utils.extensions import mail
    app.config['CONTACT_RECIPIENT'] = ''
    with mail.record_messages() as outbox:
        client.post('/contacte', data={
            'nom': 'X', 'email': 'x@x.x', 'missatge': 'm', 'assumpte': 'A',
        }, follow_redirects=False)
        assert len(outbox) == 1
        assert 'x@x.x' in outbox[0].recipients
