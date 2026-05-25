from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, Response
from utils.extensions import mail
from utils.email import send_email, get_benvinguda_soci_html
from dao import (
    noticia_dao, soci_dao, donacio_dao, categoria_dao,
    visita_noticia_dao, visita_instagram_dao, visita_log_dao,
)
from services.instagram import (
    get_all_linked_ig_media_ids, get_noticia_instagram_link,
    get_instagram_posts_sorted, find_instagram_post,
)
import uuid
import re
import time
from datetime import date, datetime

# In-memory cache pel feed unificat. TTL=30s. Invalidat manualment quan
# es publica/edita/esborra notícia o sync IG porta canvis.
_FEED_CACHE = {}      # key=(limit, offset, query, cat) → (ts, posts, total)
_FEED_TTL = 30.0


def invalidate_feed_cache():
    _FEED_CACHE.clear()


def _strip_html(html):
    if not html:
        return ''
    text = re.sub(r'<[^>]+>', ' ', html)
    text = re.sub(r'&nbsp;', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _build_unified_feed(limit=None, offset=0, query=None, categoria=None):
    cache_key = (limit, offset, (query or '').strip().lower(), (categoria or '').strip())
    cached = _FEED_CACHE.get(cache_key)
    if cached is not None:
        ts, c_posts, c_total = cached
        if (time.monotonic() - ts) < _FEED_TTL:
            return c_posts, c_total
    posts, total = _build_unified_feed_uncached(limit, offset, query, categoria)
    _FEED_CACHE[cache_key] = (time.monotonic(), posts, total)
    return posts, total


def _build_unified_feed_uncached(limit=None, offset=0, query=None, categoria=None):
    posts = []
    q = (query or '').strip().lower()
    cat_filter = (categoria or '').strip()

    try:
        linked_ig_ids = get_all_linked_ig_media_ids()
    except Exception:
        linked_ig_ids = set()

    if cat_filter:
        noticies_list = noticia_dao.list_by_categoria_nom(cat_filter)
    else:
        noticies_list = noticia_dao.list_recent()
    for n in noticies_list:
        try:
            dp = n.data_publicacio
            if isinstance(dp, datetime):
                data = dp
            elif dp:
                data = datetime.combine(dp, datetime.min.time())
            else:
                data = datetime.min
        except Exception:
            data = datetime.min
        posts.append({
            'origen': 'web',
            'titol': n.titol,
            'imatge_url': n.imatge_url,
            'preview': _strip_html(n.contingut)[:160],
            'data': data,
            'data_str': str(n.data_publicacio)[:10],
            'noticia_id': n.id,
            'ig_id': None,
            'permalink': None,
            'categories': [c.nom for c in n.categories],
        })

    try:
        for post in get_instagram_posts_sorted():
            ig_media_id = post['_id']
            if ig_media_id in linked_ig_ids:
                continue
            cat_noms = [c['nom'] for c in post.get('categories', [])]
            if cat_filter and cat_filter not in cat_noms:
                continue
            ts = post.get('timestamp', '')
            try:
                data = datetime.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S')
            except Exception:
                data = datetime.min
            posts.append({
                'origen': 'instagram',
                'titol': (post.get('titol') or post.get('caption') or '')[:80],
                'imatge_url': post.get('media_url'),
                'preview': post.get('caption') or '',
                'data': data,
                'data_str': ts[:10],
                'noticia_id': None,
                'ig_id': ig_media_id,
                'permalink': post.get('permalink'),
                'categories': cat_noms,
            })
    except Exception as e:
        current_app.logger.error("Error carregant posts Instagram: %s", e)

    posts.sort(key=lambda x: x['data'], reverse=True)

    if q:
        posts = [p for p in posts if q in (p.get('titol') or '').lower() or q in (p.get('preview') or '').lower()]

    total = len(posts)
    if offset:
        posts = posts[offset:]
    if limit:
        posts = posts[:limit]
    return posts, total


bp = Blueprint('public', __name__)


PAGE_SIZE = 6


@bp.route('/')
def index():
    cat = request.args.get('cat', '').strip()
    posts, total = _build_unified_feed(limit=PAGE_SIZE, offset=0, categoria=cat)
    all_categories = categoria_dao.list_sorted()
    return render_template('index.html', posts=posts, total=total, page_size=PAGE_SIZE,
                           all_categories=all_categories, active_cat=cat)


@bp.route('/noticies')
def llistar_noticies():
    return redirect(url_for('public.index'))


@bp.route('/robots.txt')
def robots_txt():
    body = (
        "User-agent: *\n"
        "Disallow: /admin\n"
        "Disallow: /api/\n"
        "Allow: /\n\n"
        f"Sitemap: {url_for('public.sitemap_xml', _external=True)}\n"
    )
    return Response(body, mimetype='text/plain')


@bp.route('/sitemap.xml')
def sitemap_xml():
    from services.instagram import get_instagram_posts_sorted, get_all_linked_ig_media_ids

    urls = [
        (url_for('public.index', _external=True), None, '1.0'),
        (url_for('public.fes_te_soci', _external=True), None, '0.7'),
        (url_for('public.donacio', _external=True), None, '0.6'),
        (url_for('public.contacte', _external=True), None, '0.5'),
    ]
    for n in noticia_dao.list_recent():
        lastmod = ''
        if n.data_publicacio:
            try:
                lastmod = n.data_publicacio.strftime('%Y-%m-%d')
            except Exception:
                lastmod = ''
        urls.append((url_for('public.veure_noticia', id=n.id, _external=True), lastmod, '0.8'))

    try:
        linked = get_all_linked_ig_media_ids()
        for p in get_instagram_posts_sorted():
            if p['_id'] in linked:
                continue
            lastmod = (p.get('timestamp') or '')[:10]
            urls.append((url_for('public.veure_post_instagram', ig_id=p['_id'], _external=True), lastmod, '0.7'))
    except Exception as e:
        current_app.logger.error("Sitemap IG: %s", e)

    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, prio in urls:
        parts.append('<url>')
        parts.append(f'<loc>{loc}</loc>')
        if lastmod:
            parts.append(f'<lastmod>{lastmod}</lastmod>')
        parts.append(f'<priority>{prio}</priority>')
        parts.append('</url>')
    parts.append('</urlset>')
    return Response('\n'.join(parts), mimetype='application/xml')


@bp.route('/api/feed')
def api_feed():
    from flask import jsonify, url_for, make_response
    import hashlib
    import json as _json
    offset = int(request.args.get('offset', 0))
    limit = int(request.args.get('limit', PAGE_SIZE))
    query = request.args.get('q', '')
    cat = request.args.get('cat', '')

    posts, total = _build_unified_feed(limit=limit, offset=offset, query=query, categoria=cat)

    items = []
    for p in posts:
        if p['origen'] == 'instagram':
            href = url_for('public.veure_post_instagram', ig_id=p['ig_id'])
        else:
            href = url_for('public.veure_noticia', id=p['noticia_id'])
        items.append({
            'href': href,
            'titol': p['titol'],
            'preview': p['preview'],
            'imatge_url': p['imatge_url'],
            'data_str': p['data_str'],
            'categories': p.get('categories', []),
        })

    payload = {
        'items': items,
        'has_more': (offset + limit) < total,
        'total': total,
    }
    body = _json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    etag = '"' + hashlib.md5(body.encode('utf-8')).hexdigest() + '"'

    if_none_match = request.headers.get('If-None-Match')
    if if_none_match == etag:
        resp = make_response('', 304)
    else:
        resp = make_response(body, 200)
        resp.headers['Content-Type'] = 'application/json'
    resp.headers['ETag'] = etag
    resp.headers['Cache-Control'] = 'private, max-age=30'
    return resp


@bp.route('/publicacio/instagram/<ig_id>')
def veure_post_instagram(ig_id):
    post = find_instagram_post(ig_id)
    if not post:
        return redirect(url_for('public.index'))

    visita_log_dao.log('instagram', ig_id, commit=False)
    visita = visita_instagram_dao.increment(ig_id)
    visites = visita.comptador

    return render_template('post_instagram.html', post=post, visites=visites)


@bp.route('/noticia/<int:id>')
def veure_noticia(id):
    noticia = noticia_dao.get_or_404(id)

    visita_log_dao.log('noticia', str(id), commit=False)
    visita = visita_noticia_dao.increment(id)
    visites = visita.comptador

    try:
        instagram_link = get_noticia_instagram_link(id)
    except Exception:
        instagram_link = None

    return render_template('noticia_detall.html', noticia=noticia, visites=visites, instagram_link=instagram_link)


def validate_nif(nif):
    nif = nif.upper().replace("-", "").replace(" ", "")
    if len(nif) != 9:
        return False
    digits = nif[:8]
    letter = nif[8]
    if not digits.isdigit() or not letter.isalpha():
        return False
    mapping = "TRWAGMYFPDXBNJZSQVHLCKE"
    return mapping[int(digits) % 23] == letter


@bp.route('/fes-te-soci', methods=['GET', 'POST'])
def fes_te_soci():
    if request.method == 'POST':
        form_data = request.form.to_dict()
        nif = form_data.get('nif', '').strip().upper()

        errors = []
        if not nif or not validate_nif(nif):
            errors.append("El NIF/DNI no és vàlid (ha de tenir 8 números i la lletra correcta al final).")

        if not form_data.get('tipus_pagament'):
            errors.append("Has de seleccionar un mètode de pagament.")

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('fes_te_soci.html', form_data=form_data)

        existent_nif = soci_dao.by_nif(nif)
        if existent_nif:
            flash(f"Ja existeix un soci registrat amb el NIF {nif}.", 'error')
            return render_template('fes_te_soci.html', form_data=form_data)

        existent_email = soci_dao.by_email(form_data.get('email', ''))
        if existent_email:
            flash(f"L'email {form_data.get('email')} ja està associat a un soci.", 'error')
            return render_template('fes_te_soci.html', form_data=form_data)

        tipus_quota = form_data.get('tipus_quota', '30')
        if tipus_quota == 'altra' and form_data.get('altra_quota'):
            try:
                quota_anual = float(form_data['altra_quota'])
                if quota_anual < 30.0:
                    quota_anual = 30.0
            except ValueError:
                quota_anual = 30.0
        else:
            quota_anual = 30.0

        tipus_pagament = form_data.get('tipus_pagament', 'transferencia')
        iban_str = None
        if tipus_pagament == 'domiciliacio':
            control = form_data.get('iban_control', '')
            entitat = form_data.get('iban_entitat', '')
            sucursal = form_data.get('iban_sucursal', '')
            dc = form_data.get('iban_dc', '')
            compte = form_data.get('iban_compte', '')
            if control and entitat and sucursal and dc and compte:
                iban_str = f"ES{control} {entitat} {sucursal} {dc} {compte}"

        prefix = form_data.get('prefix', '+34')
        telefon_complet = f"{prefix} {form_data.get('telefon', '')}"

        session['soci_pendent'] = {
            'nif': nif,
            'nom': form_data.get('nom', ''),
            'primer_cognom': form_data.get('primer_cognom', ''),
            'segon_cognom': form_data.get('segon_cognom', ''),
            'email': form_data.get('email', ''),
            'telefon': telefon_complet,
            'data_naixement': form_data.get('data_naixement', ''),
            'professio': form_data.get('professio', ''),
            'adreca': form_data.get('adreca', ''),
            'adreca2': form_data.get('adreca2', ''),
            'codi_postal': form_data.get('codi_postal', ''),
            'municipi': form_data.get('municipi', ''),
            'provincia': form_data.get('provincia', ''),
            'pais': form_data.get('pais', 'Espanya'),
            'quota_anual': quota_anual,
            'tipus_pagament': tipus_pagament,
            'iban': iban_str,
        }

        return redirect(url_for('public.pagament'))

    return render_template('fes_te_soci.html', form_data={})


@bp.route('/pagament')
def pagament():
    pendent = session.get('soci_pendent')
    if not pendent:
        flash('La sessió ha expirat o no hi ha cap registre pendent. Torna a omplir el formulari.', 'error')
        return redirect(url_for('public.fes_te_soci'))
    metode = pendent.get('tipus_pagament', 'transferencia')
    quota = pendent.get('quota_anual', 30.0)
    return render_template('pagament.html', pendent=pendent, metode=metode, quota=quota)


@bp.route('/pagament/confirmar')
def pagament_confirmar():
    pendent = session.pop('soci_pendent', None)
    if not pendent:
        flash('La sessió ha expirat. Torna a omplir el formulari.', 'error')
        return redirect(url_for('public.fes_te_soci'))
    try:
        token_baixa = str(uuid.uuid4())
        data_naixement = None
        dn_str = pendent.get('data_naixement', '')
        if dn_str:
            data_naixement = datetime.strptime(dn_str, '%Y-%m-%d').date()

        nou_soci = soci_dao.create(
            nif=pendent['nif'],
            nom=pendent['nom'],
            primer_cognom=pendent['primer_cognom'],
            segon_cognom=pendent['segon_cognom'],
            cognoms=f"{pendent['primer_cognom']} {pendent['segon_cognom']}",
            email=pendent['email'],
            telefon=pendent['telefon'],
            data_naixement=data_naixement,
            professio=pendent.get('professio'),
            adreca=pendent.get('adreca'),
            adreca2=pendent.get('adreca2'),
            codi_postal=pendent.get('codi_postal'),
            municipi=pendent.get('municipi'),
            ciutat=pendent.get('municipi'),
            provincia=pendent.get('provincia'),
            pais=pendent.get('pais', 'Espanya'),
            quota_anual=pendent['quota_anual'],
            tipus_pagament=pendent['tipus_pagament'],
            iban=pendent.get('iban'),
            data_alta=date.today(),
            token_baixa=token_baixa,
        )

        html = get_benvinguda_soci_html(nou_soci, token_baixa)
        send_email(mail, "Benvingut/da a l'Associació!", [nou_soci.email], html)

        return render_template('pagament_confirmat.html', soci=nou_soci,
                               import_pagament=float(nou_soci.quota_anual or 0),
                               tipus_pagament='soci')
    except Exception as e:
        soci_dao.rollback()
        flash(f'Error al confirmar el registre: {e}', 'error')
        return redirect(url_for('public.fes_te_soci'))


@bp.route('/pagament/confirmat')
def pagament_confirmat():
    pag = session.pop('ultim_pagament', None)
    import_pagament = pag.get('import') if pag else None
    tipus_pagament = pag.get('tipus') if pag else None
    return render_template('pagament_confirmat.html', soci=None,
                           import_pagament=import_pagament,
                           tipus_pagament=tipus_pagament)


@bp.route('/soci/baixa/<token>')
def soci_baixa(token):
    soci = soci_dao.by_token_baixa(token)
    if soci:
        soci_dao.mark_baixa(soci)
        flash(f'La baixa de {soci.nom} {soci.cognoms or ""} ha estat processada. '
              f'Lamentem la teva marxa.', 'success')
    else:
        flash('L\'enllaç de baixa no és vàlid.', 'error')
    return redirect(url_for('public.index'))


@bp.route('/baixa-soci', methods=['POST'])
def baixa_soci_solicitud():
    nif = request.form.get('nif', '').strip().upper()
    email = request.form.get('email', '').strip().lower()

    if not nif or not email:
        flash('Introdueix el NIF i l\'email amb el qual et vas registrar.', 'error')
        return redirect(request.referrer or url_for('public.index'))

    missatge = ('Si les teves dades coincideixen amb les del nostre registre, '
                'rebràs un email amb les instruccions per completar la baixa.')

    soci = soci_dao.by_nif_email(nif, email)
    if soci and not soci.data_baixa:
        if not soci.token_baixa:
            soci_dao.update(soci, token_baixa=str(uuid.uuid4()))

        url_baixa = url_for('public.soci_baixa', token=soci.token_baixa, _external=True)
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
          <div style="background:#d32f2f;color:white;padding:20px;text-align:center;">
            <h2>AMCTE - Associació Mima el Cor</h2>
            <p style="margin:0;font-size:14px;opacity:0.8;">Terres de l'Ebre</p>
          </div>
          <div style="padding:30px;">
            <p>Hola <b>{soci.nom}</b>,</p>
            <p>Hem rebut una sol·licitud de baixa com a soci. Si has estat tu, fes clic al botó:</p>
            <a href="{url_baixa}"
               style="display:inline-block;background:#d32f2f;color:white;padding:12px 24px;
                      border-radius:6px;text-decoration:none;margin:15px 0;">
               Confirmar la meva baixa
            </a>
            <p style="color:#999;font-size:0.85rem;">Si no has sol·licitat la baixa,
               ignora aquest correu. El teu compte segueix actiu.</p>
          </div>
        </div>"""
        send_email(mail, 'Sol·licitud de baixa de soci', [soci.email], html)

    flash(missatge, 'success')
    return redirect(request.referrer or url_for('public.fes_te_soci'))


@bp.route('/donacio', methods=['GET', 'POST'])
def donacio():
    if request.method == 'POST':
        form_data = request.form.to_dict()

        import_str = form_data.get('import_donacio', '').strip()
        altra_str = form_data.get('altra_import', '').strip()
        if not import_str and altra_str:
            import_str = altra_str
        try:
            import_val = float(import_str) if import_str else 0
        except ValueError:
            import_val = 0

        if import_val <= 0:
            flash('Si us plau, especifica un import vàlid per a la donació.', 'error')
            return render_template('donacio.html', form_data=form_data)

        try:
            donacio_dao.create(
                import_=import_val,
                data=date.today(),
                metode_pagament=form_data.get('metode_pagament', 'paypal'),
                nom_donant=f"{form_data.get('nom_donant', '')} {form_data.get('cognoms_donant', '')}".strip(),
                email_donant=form_data.get('email_donant'),
            )
            flash(f'¡Gràcies per la teva donació de {import_val:.2f}€! Rebràs el certificat al teu email.', 'success')
            session['ultim_pagament'] = {'import': import_val, 'tipus': 'donacio'}
            return redirect(url_for('public.pagament_confirmat'))
        except Exception as e:
            donacio_dao.rollback()
            flash(f'Error en processar la donació: {e}', 'error')
            return render_template('donacio.html', form_data=form_data)

    return render_template('donacio.html', form_data={})


@bp.route('/contacte', methods=['GET', 'POST'])
def contacte():
    if request.method == 'POST':
        nom = request.form.get('nom', '').strip()
        email = request.form.get('email', '').strip()
        assumpte = request.form.get('assumpte', 'Consulta web').strip()
        missatge = request.form.get('missatge', '').strip()

        if not nom or not email or not missatge:
            flash('Si us plau, omple tots els camps obligatoris.', 'error')
            return render_template('contacte.html', form_data=request.form)

        try:
            missatge_html = missatge.replace(chr(10), '<br>')
            html_user = f"""
            <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;border:1px solid #eee;border-radius:8px;overflow:hidden;">
              <div style="background:#d32f2f;color:white;padding:20px;text-align:center;">
                <h2>AMCTE - Contacte</h2>
              </div>
              <div style="padding:30px;">
                <p>Hola <b>{nom}</b>,</p>
                <p>Hem rebut el teu missatge. Ens posarem en contacte amb tu com més aviat millor.</p>
                <div style="background:#f8fafc;padding:15px;border-left:4px solid #d32f2f;margin-top:20px;">
                  <p style="margin-top:0;"><strong>Assumpte:</strong> {assumpte}</p>
                  <p style="margin-bottom:0;"><strong>Missatge:</strong><br>{missatge_html}</p>
                </div>
              </div>
            </div>
            """
            send_email(mail, f'Rebut: {assumpte}', [email], html_user)

            destinatari = current_app.config.get('CONTACT_RECIPIENT')
            if destinatari:
                html_intern = f"""
                <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;border:1px solid #eee;border-radius:8px;overflow:hidden;">
                  <div style="background:#d32f2f;color:white;padding:20px;text-align:center;">
                    <h2>AMCTE - Nou missatge de contacte</h2>
                  </div>
                  <div style="padding:30px;">
                    <p><strong>De:</strong> {nom} &lt;{email}&gt;</p>
                    <p><strong>Assumpte:</strong> {assumpte}</p>
                    <div style="background:#f8fafc;padding:15px;border-left:4px solid #d32f2f;margin-top:15px;">
                      <p style="margin:0;">{missatge_html}</p>
                    </div>
                    <p style="color:#999;font-size:12px;margin-top:25px;">Per respondre, escriu directament a {email}.</p>
                  </div>
                </div>
                """
                send_email(mail, f'[Contacte web] {assumpte} — {nom}', [destinatari], html_intern)

            flash('El teu missatge s\'ha enviat correctament. Rebràs una còpia al teu correu.', 'success')
            return redirect(url_for('public.contacte'))
        except Exception as e:
            flash(f'Hi ha hagut un error en enviar el missatge: {str(e)}', 'error')
            return render_template('contacte.html', form_data=request.form)

    return render_template('contacte.html', form_data={})


@bp.route('/politica-cookies')
def politica_cookies():
    return render_template('politica_cookies.html')


@bp.route('/politica-privacitat')
def politica_privacitat():
    return render_template('politica_privacitat.html')
