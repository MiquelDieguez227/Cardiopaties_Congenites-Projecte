from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify, Response
import csv
import io
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from utils.extensions import mail, limiter
from utils.email import send_email, get_newsletter_email_html
from utils.images import optimize_image
import os
from datetime import date, datetime
import requests
from dao import (
    noticia_dao, usuari_dao, soci_dao, donacio_dao, subscriptor_dao,
    categoria_dao, instagram_post_dao, instagram_excluded_dao,
    visita_noticia_dao, visita_instagram_dao, visita_log_dao,
)
from services.instagram import (
    save_noticia_instagram_link, get_noticia_instagram_link,
    get_all_linked_ig_media_ids, get_instagram_posts_sorted,
    find_instagram_post, delete_instagram_post, delete_noticia_instagram_link,
    update_instagram_post, find_noticia_instagram_link_by_ig_media_id,
    generate_noticies_analytics, generate_socis_analytics, generate_donacions_analytics,
    get_noticies_stats, get_socis_stats, get_donacions_stats,
)

bp = Blueprint('admin', __name__, url_prefix='/admin')
bp.strict_slashes = False


@bp.route('/', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = usuari_dao.by_username(username)
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash(f'Benvingut {user.username}!', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Usuari o contrasenya incorrectes.', 'error')
    return render_template('login.html')


@bp.route('/logout')
def logout():
    session.clear()
    flash('Has tancat la sessió.', 'success')
    return redirect(url_for('admin.login'))


@bp.route('/categories/nova', methods=['POST'])
def crear_categoria_ajax():
    if 'user_id' not in session:
        return jsonify({'error': 'No autenticat'}), 401
    nom = (request.form.get('nom') or '').strip()
    if not nom:
        return jsonify({'error': 'Nom buit'}), 400
    if len(nom) > 50:
        return jsonify({'error': 'Nom massa llarg (màx 50)'}), 400
    existent = categoria_dao.find_case_insensitive(nom)
    if existent:
        return jsonify({'id': existent.id, 'nom': existent.nom, 'existia': True})
    try:
        nova = categoria_dao.create(nom=nom)
        return jsonify({'id': nova.id, 'nom': nova.nom, 'existia': False})
    except Exception as e:
        categoria_dao.rollback()
        return jsonify({'error': str(e)}), 500


@bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    noticies = noticia_dao.list_recent()
    socis = soci_dao.list_recent_alta()

    subscripcions = [
        {'email': s.email, 'data': s.data, 'token': s.token}
        for s in subscriptor_dao.list_all()
    ]

    all_content = []

    noticies_ig_links = {}
    for n in noticies:
        link = get_noticia_instagram_link(n.id)
        if link and link.get('ig_media_id'):
            noticies_ig_links[n.id] = {
                'ig_media_id': link['ig_media_id'],
                'permalink': link.get('permalink', ''),
            }

    for n in noticies:
        try:
            dp = n.data_publicacio
            if isinstance(dp, datetime):
                data_sort = dp
            elif dp:
                data_sort = datetime.combine(dp, datetime.min.time())
            else:
                data_sort = datetime.min
        except Exception:
            data_sort = datetime.min
        all_content.append({
            'origen': 'web',
            'titol': n.titol,
            'imatge_url': n.imatge_url,
            'data_str': str(n.data_publicacio)[:10],
            'data_sort': data_sort,
            'noticia_id': n.id,
            'ig_id': noticies_ig_links.get(n.id, {}).get('ig_media_id'),
            'ig_permalink': noticies_ig_links.get(n.id, {}).get('permalink', ''),
        })

    try:
        linked_ids = get_all_linked_ig_media_ids()
        for p in get_instagram_posts_sorted():
            ig_media_id = p['_id']
            if ig_media_id in linked_ids:
                continue
            ts = p.get('timestamp', '')
            try:
                data_sort = datetime.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S')
            except Exception:
                data_sort = datetime.min
            all_content.append({
                'origen': 'instagram',
                'titol': (p.get('titol') or p.get('caption') or '')[:80],
                'imatge_url': p.get('media_url'),
                'data_str': ts[:10],
                'data_sort': data_sort,
                'noticia_id': None,
                'ig_id': ig_media_id,
                'ig_permalink': p.get('permalink', ''),
            })
    except Exception:
        pass

    all_content.sort(key=lambda x: x['data_sort'], reverse=True)

    admins = usuari_dao.list_ordered()

    return render_template('dashboard.html',
                           noticies=noticies,
                           socis=socis,
                           subscripcions=subscripcions,
                           all_content=all_content,
                           admins=admins)


@bp.route('/noticies/nova', methods=['GET', 'POST'])
def nova_noticia():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    if request.method == 'POST':
        titol = request.form['titol']
        contingut = request.form['contingut']
        imatge_url = request.form.get('imatge_url')
        enllac_extern = request.form.get('enllac_extern')
        text_align = request.form.get('text_align', 'left')

        if 'imatge_file' in request.files:
            file = request.files['imatge_file']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(filepath)
                filepath = optimize_image(filepath)
                if filepath is None:
                    flash('Fitxer no vàlid: ha de ser una imatge (JPG/PNG/GIF/WEBP) i pesar menys de 10 MB.', 'error')
                    all_categories = categoria_dao.list_sorted()
                    return render_template('noticia_form.html', noticia=None, all_categories=all_categories)
                imatge_url = url_for('static', filename=f'uploads/{os.path.basename(filepath)}')

        try:
            nova = noticia_dao.create(
                commit=False,
                titol=titol, contingut=contingut, imatge_url=imatge_url,
                enllac_extern=enllac_extern, usuari_id=session['user_id'], origen='web',
                text_align=text_align,
            )
            cat_ids = request.form.getlist('categories')
            noticia_dao.set_categories(nova, cat_ids, commit=False)
            noticia_dao.commit()

            if request.form.get('publicar_instagram') == 'on':
                try:
                    import time as _time
                    token = os.getenv('META_APP_TOKEN')
                    ig_id = "17841439282159465"

                    public_url = request.form.get('imatge_url')
                    if 'imatge_file' in request.files and file and file.filename != '':
                        with open(filepath, 'rb') as f:
                            tmp_resp = requests.post('https://tmpfiles.org/api/v1/upload', files={'file': f}).json()
                            if tmp_resp.get('status') == 'success':
                                raw_url = tmp_resp['data']['url'].replace('tmpfiles.org/', 'tmpfiles.org/dl/')
                                public_url = raw_url.replace('http://', 'https://')

                    if public_url:
                        from utils.html import html_to_text
                        caption_plain = html_to_text(contingut)
                        caption_ig = caption_plain[:2197] + '...' if len(caption_plain) > 2200 else caption_plain
                        creation_resp = requests.post(f'https://graph.facebook.com/v20.0/{ig_id}/media', params={
                            'image_url': public_url,
                            'caption': caption_ig,
                            'access_token': token
                        }).json()

                        if 'id' in creation_resp:
                            creation_id = creation_resp['id']
                            for _ in range(10):
                                _time.sleep(3)
                                status_resp = requests.get(
                                    f'https://graph.facebook.com/v20.0/{creation_id}',
                                    params={'fields': 'status_code', 'access_token': token}
                                ).json()
                                status = status_resp.get('status_code', '')
                                if status == 'FINISHED':
                                    break
                                if status == 'ERROR':
                                    flash("Error processant la imatge a Meta.", 'warning')
                                    raise Exception("Meta container status: ERROR")
                            pub_resp = requests.post(f'https://graph.facebook.com/v20.0/{ig_id}/media_publish', params={
                                'creation_id': creation_id,
                                'access_token': token
                            }).json()
                            if 'id' in pub_resp:
                                ig_media_id = pub_resp['id']
                                try:
                                    link_resp = requests.get(f'https://graph.facebook.com/v20.0/{ig_media_id}', params={
                                        'fields': 'permalink',
                                        'access_token': token
                                    }).json()
                                    permalink = link_resp.get('permalink', '')
                                except Exception:
                                    permalink = ''
                                save_noticia_instagram_link(nova.id, ig_media_id, permalink)
                                flash('La notícia també ha estat pujada a Instagram!', 'success')
                            else:
                                flash(f"Error publicant a IG: {pub_resp.get('error', {}).get('message')}", 'warning')
                        else:
                            flash(f"Error carregant imatge a Meta: {creation_resp.get('error', {}).get('message')}", 'warning')
                    else:
                        flash("No es pot publicar a Instagram si no has adjuntat cap imatge.", 'warning')
                except Exception as ig_err:
                    flash(f"Error crític pujant a Instagram: {str(ig_err)}", 'danger')

            url_noticia = url_for('public.veure_noticia', id=nova.id, _external=True)
            for sub in subscriptor_dao.list_all():
                html, inline_imgs = get_newsletter_email_html(nova, url_noticia, sub.token)
                send_email(mail, f'Nova notícia: {nova.titol}', [sub.email], html,
                           inline_images=inline_imgs)

            flash('Notícia publicada!', 'success')
            return redirect(url_for('admin.dashboard'))
        except Exception as e:
            noticia_dao.rollback()
            flash(f'Error: {e}', 'error')

    all_categories = categoria_dao.list_sorted()
    return render_template('noticia_form.html', noticia=None, all_categories=all_categories)


@bp.route('/noticies/editar/<int:id>', methods=['GET', 'POST'])
def editar_noticia(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    noticia = noticia_dao.get_or_404(id)

    if request.method == 'POST':
        noticia.titol = request.form['titol']
        noticia.contingut = request.form['contingut']
        noticia.imatge_url = request.form.get('imatge_url')
        noticia.enllac_extern = request.form.get('enllac_extern')
        noticia.text_align = request.form.get('text_align', 'left')

        if 'imatge_file' in request.files:
            file = request.files['imatge_file']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(filepath)
                filepath = optimize_image(filepath)
                if filepath is None:
                    flash('Fitxer no vàlid: ha de ser una imatge (JPG/PNG/GIF/WEBP) i pesar menys de 10 MB.', 'error')
                    all_categories = categoria_dao.list_sorted()
                    instagram_link = get_noticia_instagram_link(noticia.id)
                    return render_template('noticia_form.html', noticia=noticia, all_categories=all_categories,
                                           instagram_link=instagram_link)
                noticia.imatge_url = url_for('static', filename=f'uploads/{os.path.basename(filepath)}')

        cat_ids = request.form.getlist('categories')
        noticia_dao.set_categories(noticia, cat_ids, commit=False)

        try:
            noticia_dao.commit()
            flash('Canvis guardats!', 'success')

            link = get_noticia_instagram_link(noticia.id)
            if link and link.get('ig_media_id'):
                permalink = link.get('permalink', '')
                flash(f'Notícia actualitzada. Si vols editar el caption d\'Instagram, fes-ho manualment: <a href="{permalink}" target="_blank" style="color:#dc2626;font-weight:600;">Obre el post ↗</a>', 'ig_manual')

            return redirect(url_for('admin.dashboard'))
        except Exception as e:
            noticia_dao.rollback()
            flash(f'Error: {e}', 'error')

    all_categories = categoria_dao.list_sorted()
    instagram_link = get_noticia_instagram_link(noticia.id)
    return render_template('noticia_form.html', noticia=noticia, all_categories=all_categories,
                           instagram_link=instagram_link)


@bp.route('/noticies/esborrar/<int:id>', methods=['POST'])
def esborrar_noticia(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    noticia = noticia_dao.get_or_404(id)
    try:
        link = get_noticia_instagram_link(id)
        if link and link.get('ig_media_id'):
            delete_noticia_instagram_link(id)
            delete_instagram_post(link['ig_media_id'])

        noticia_dao.delete(noticia)
        flash('Notícia esborrada.', 'success')
    except Exception as e:
        noticia_dao.rollback()
        flash(f'Error: {e}', 'error')

    return redirect(url_for('admin.dashboard'))


@bp.route('/newsletter')
def admin_newsletter():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    subscripcions = [
        {'email': s.email, 'data': s.data, 'token': s.token}
        for s in subscriptor_dao.list_all()
    ]
    return render_template('admin_newsletter.html', subscripcions=subscripcions)


@bp.route('/newsletter/baixa/<token>', methods=['POST'])
def admin_newsletter_baixa(token):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    sub = subscriptor_dao.get(token)
    if sub:
        email = sub.email
        subscriptor_dao.delete(sub)
        flash(f'Subscriptor {email} donat de baixa del newsletter.', 'success')
    else:
        flash('Subscripció no trobada.', 'error')
    return redirect(url_for('admin.dashboard') + '#subscriptors')


@bp.route('/socis')
def admin_socis():
    return redirect(url_for('admin.dashboard') + '#socis')


@bp.route('/socis/baixa/<int:id>')
def admin_soci_baixa(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    soci = soci_dao.get_or_404(id)
    soci_dao.mark_baixa(soci)
    flash(f'Soci {soci.nom} donat de baixa correctament.', 'success')
    return redirect(url_for('admin.dashboard') + '#socis')


@bp.route('/socis/alta/<int:id>')
def admin_soci_alta(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    soci = soci_dao.get_or_404(id)
    soci_dao.mark_alta(soci)
    flash(f'Soci {soci.nom} Donat d\'alta correctament.', 'success')
    return redirect(url_for('admin.dashboard') + '#socis')


@bp.route('/socis/esborrar/<int:id>')
def admin_soci_esborrar(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    soci = soci_dao.get_or_404(id)
    nom_soci = soci.nom
    soci_dao.delete(soci)
    flash(f'Soci {nom_soci} esborrat definitivament de la base de dades.', 'success')
    return redirect(url_for('admin.dashboard') + '#socis')


@bp.route('/instagram/sync')
def instagram_sync():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    try:
        from services.instagram import sync_instagram_posts
        noves, total, updated_ig_ids = sync_instagram_posts()

        for ig_id in updated_ig_ids:
            link = find_noticia_instagram_link_by_ig_media_id(ig_id)
            if link:
                post = find_instagram_post(ig_id)
                if post:
                    noticia = noticia_dao.get(link['_id'])
                    # Només sincronitzar caption→contingut si la notícia ve d'Instagram.
                    # Per posts origen='web' el contingut és HTML del Quill — no sobreescriure.
                    if noticia and noticia.origen == 'instagram':
                        nou_caption = post.get('caption') or ''
                        if noticia.contingut != nou_caption:
                            noticia_dao.update(noticia, contingut=nou_caption)

        flash(f"Sincronització completada! {noves} publicacions noves. Total: {total}.", 'success')
    except Exception as e:
        flash(f"Error sincronitzant Instagram: {str(e)}", 'danger')
    return redirect(url_for('admin.dashboard'))


@bp.route('/instagram/esborrar/<ig_media_id>', methods=['POST'])
def esborrar_post_instagram(ig_media_id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    try:
        instagram_excluded_dao.add_if_missing(ig_media_id)
        delete_instagram_post(ig_media_id)
        instagram_excluded_dao.commit()
        flash('Post eliminat del portal. Si vols esborrar-lo d\'Instagram, fes-ho manualment.', 'success')
    except Exception as e:
        instagram_excluded_dao.rollback()
        flash(f"Error esborrant post: {str(e)}", 'danger')
    return redirect(url_for('admin.dashboard'))


@bp.route('/instagram/editar/<ig_media_id>', methods=['GET', 'POST'])
def editar_post_instagram(ig_media_id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    post_obj = instagram_post_dao.get(ig_media_id)
    if not post_obj:
        flash('Post no trobat.', 'danger')
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        updates = {
            'caption': request.form.get('caption', '').strip(),
            'titol': request.form.get('titol', '').strip(),
        }

        imatge_url = request.form.get('imatge_url', '').strip()
        if 'imatge_file' in request.files:
            file = request.files['imatge_file']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(filepath)
                filepath = optimize_image(filepath)
                if filepath is None:
                    flash('Fitxer no vàlid: ha de ser una imatge (JPG/PNG/GIF/WEBP) i pesar menys de 10 MB.', 'error')
                    post = find_instagram_post(ig_media_id)
                    all_categories = categoria_dao.list_sorted()
                    return render_template('instagram_edit.html', post=post, all_categories=all_categories)
                imatge_url = url_for('static', filename=f'uploads/{os.path.basename(filepath)}')
        if imatge_url:
            updates['media_url'] = imatge_url

        update_instagram_post(ig_media_id, updates)

        cat_ids = request.form.getlist('categories')
        post_obj.categories = categoria_dao.by_ids([int(c) for c in cat_ids]) if cat_ids else []
        instagram_post_dao.commit()

        flash('Post actualitzat al portal!', 'success')
        return redirect(url_for('admin.dashboard'))

    post = find_instagram_post(ig_media_id)
    all_categories = categoria_dao.list_sorted()
    return render_template('instagram_edit.html', post=post, all_categories=all_categories)


@bp.route('/usuaris/nou', methods=['GET', 'POST'])
def nou_admin():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not username or not email or not password:
            error = 'Tots els camps són obligatoris.'
        elif len(password) < 8:
            error = 'La contrasenya ha de tenir mínim 8 caràcters.'
        elif not any(c.isupper() for c in password):
            error = 'La contrasenya ha de contenir almenys una lletra majúscula.'
        elif not any(c.isdigit() for c in password):
            error = 'La contrasenya ha de contenir almenys un número.'
        elif usuari_dao.by_email(email):
            error = f'Ja existeix un administrador amb el correu {email}.'
        else:
            usuari_dao.create(
                username=username,
                email=email,
                password_hash=generate_password_hash(password),
                role='admin',
            )
            flash('Administrador creat correctament.', 'success')
            return redirect(url_for('admin.dashboard') + '#admins')

    return render_template('admin_usuari_form.html', error=error)


@bp.route('/usuaris/esborrar/<int:id>', methods=['POST'])
def esborrar_admin(id):
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    if id == session['user_id']:
        flash('No et pots esborrar a tu mateix.', 'error')
        return redirect(url_for('admin.dashboard') + '#admins')

    if usuari_dao.count() <= 1:
        flash('No es pot esborrar l\'últim administrador.', 'error')
        return redirect(url_for('admin.dashboard') + '#admins')

    admin = usuari_dao.get_or_404(id)
    usuari_dao.delete(admin)
    flash('Administrador esborrat.', 'success')
    return redirect(url_for('admin.dashboard') + '#admins')


def _csv_response(rows, header, filename):
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(header)
    for r in rows:
        writer.writerow(r)
    return Response(
        '﻿' + buf.getvalue(),
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@bp.route('/export/socis.csv')
def export_socis_csv():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    socis = soci_dao.list_recent_alta()
    header = ['ID', 'NIF', 'Nom', 'Primer cognom', 'Segon cognom', 'Email', 'Telèfon',
              'Data naixement', 'Quota anual', 'Mètode pagament', 'IBAN', 'Data alta', 'Data baixa']
    rows = [[s.id, s.nif, s.nom, s.primer_cognom or '', s.segon_cognom or '', s.email, s.telefon or '',
             s.data_naixement.isoformat() if s.data_naixement else '', s.quota_anual, s.tipus_pagament or '',
             s.iban or '', s.data_alta.isoformat() if s.data_alta else '',
             s.data_baixa.isoformat() if s.data_baixa else ''] for s in socis]
    return _csv_response(rows, header, 'socis.csv')


@bp.route('/export/donacions.csv')
def export_donacions_csv():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    donacions = donacio_dao.list_recent()
    header = ['ID', 'Import (€)', 'Data', 'Mètode pagament', 'Nom donant', 'Email donant']
    rows = [[d.id, d.import_, d.data.isoformat() if d.data else '', d.metode_pagament or '',
             d.nom_donant or '', d.email_donant or ''] for d in donacions]
    return _csv_response(rows, header, 'donacions.csv')


@bp.route('/export/visites.csv')
def export_visites_csv():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))
    header = ['Tipus', 'ID', 'Títol/Caption', 'Visites']
    rows = []
    for v in visita_noticia_dao.list_all():
        n = noticia_dao.get(v.noticia_id)
        if n:
            rows.append(['noticia', n.id, n.titol, v.comptador])
    for v in visita_instagram_dao.list_all():
        p = instagram_post_dao.get(v.ig_id)
        if p:
            rows.append(['instagram', p.ig_id, (p.titol or (p.caption or '')[:60]), v.comptador])
    return _csv_response(rows, header, 'visites.csv')


@bp.route('/estadistiques')
def estadistiques():
    if 'user_id' not in session:
        return redirect(url_for('admin.login'))

    from datetime import datetime, timedelta
    from collections import Counter

    noticies = noticia_dao.list_with_relations()
    socis = soci_dao.list_all()
    donacions = donacio_dao.list_all()

    generate_noticies_analytics(noticies)
    generate_socis_analytics(socis)
    generate_donacions_analytics(donacions)

    # Visites darrers 30 dies
    fa_30_dies = datetime.utcnow() - timedelta(days=29)
    logs = visita_log_dao.since(fa_30_dies)
    per_dia = Counter()
    per_dia_noticia = Counter()
    per_dia_ig = Counter()
    for L in logs:
        dia = L.ts.strftime('%Y-%m-%d')
        per_dia[dia] += 1
        if L.target_type == 'noticia':
            per_dia_noticia[dia] += 1
        else:
            per_dia_ig[dia] += 1

    labels = [(fa_30_dies + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(30)]
    visites_chart = {
        'labels': labels,
        'total': [per_dia.get(d, 0) for d in labels],
        'noticies': [per_dia_noticia.get(d, 0) for d in labels],
        'instagram': [per_dia_ig.get(d, 0) for d in labels],
        'total_30d': sum(per_dia.values()),
    }

    return render_template(
        'estadistiques.html',
        noticies_stats=get_noticies_stats(),
        socis_stats=get_socis_stats(),
        donacions_stats=get_donacions_stats(),
        visites_chart=visites_chart,
    )
