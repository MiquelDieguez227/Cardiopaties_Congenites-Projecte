"""
Script per obtenir un Page Access Token permanent de Meta/Instagram.

INSTRUCCIONS:
1. Omple les tres variables de la secció "CONFIGURACIÓ" amb les teves dades.
2. Executa: python get_permanent_token.py
3. Copia el PAGE ACCESS TOKEN que apareix i enganxa'l al fitxer .env:
       META_APP_TOKEN=el_token_copiat_aqui
"""

import requests

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓ — Canvia aquests tres valors amb les teves dades
# ─────────────────────────────────────────────────────────────────────────────

APP_ID = 'POSA_AQUI_EL_APP_ID'
# → Es troba a: Meta for Developers → La teva app → Información básica → Identificador de l'app

APP_SECRET = 'POSA_AQUI_EL_APP_SECRET'
# → Es troba a: Meta for Developers → La teva app → Información básica → Clave secreta (clic a "Mostrar")

TEMP_TOKEN = 'POSA_AQUI_EL_TOKEN_TEMPORAL'
# → Es genera a: https://developers.facebook.com/tools/explorer
# → Selecciona la teva app → "Generar token d'accés" → marca els permisos → copia el token llarg que es genera (és temporal, expira en 1-2h)

# ─────────────────────────────────────────────────────────────────────────────

print('=' * 60)
print(' GENERADOR DE PAGE ACCESS TOKEN PERMANENT - AMCTE')
print('=' * 60)

print('\n--- PAS A: Intercanviant per Long-Lived User Token (60 dies) ---')
resp_a = requests.get('https://graph.facebook.com/v20.0/oauth/access_token', params={
    'grant_type': 'fb_exchange_token',
    'client_id': APP_ID,
    'client_secret': APP_SECRET,
    'fb_exchange_token': TEMP_TOKEN
})
data_a = resp_a.json()

if 'access_token' in data_a:
    long_lived_token = data_a['access_token']
    expires = data_a.get('expires_in', 0)
    print(f'✓ Long-Lived User Token obtingut! Expira en: {int(expires)//86400} dies')

    print('\n--- PAS B: Obtenint Page Access Token (NO expira mai) ---')
    resp_b = requests.get('https://graph.facebook.com/v20.0/me/accounts', params={
        'access_token': long_lived_token
    })
    data_b = resp_b.json()

    if 'data' in data_b and len(data_b['data']) > 0:
        for page in data_b['data']:
            print(f'\nPàgina trobada: {page.get("name")}')
            print(f'\n{"=" * 60}')
            print(' PAGE ACCESS TOKEN (permanent — no expira mai):')
            print(f'{"=" * 60}')
            print(page.get('access_token', 'N/A'))
            print(f'{"=" * 60}')
            print('\n→ Copia aquest token i enganxa\'l al fitxer .env:')
            print('   META_APP_TOKEN=<el token de dalt>')
    else:
        print('✗ Error PAS B:', data_b)
else:
    print('✗ Error PAS A:', data_a)
    print('  Comprova que el SHORT_TOKEN és vàlid i no ha expirat.')
