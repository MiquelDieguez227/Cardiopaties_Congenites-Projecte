"""Capa d'integració amb Instagram Graph API + helpers d'analytics."""
import os
import requests
from flask import current_app
from database.sql import db
from collections import Counter


# ── Instagram posts ────────────────────────────────────────────────────────────

def _post_to_dict(p):
    return {
        '_id': p.ig_id,
        'id': p.ig_id,
        'caption': p.caption,
        'media_url': p.media_url,
        'permalink': p.permalink,
        'timestamp': p.timestamp or '',
        'media_type': p.media_type,
        'titol': p.titol,
        'categories': [{'id': c.id, 'nom': c.nom} for c in p.categories],
    }


def get_instagram_posts_sorted():
    from models.sql_models import InstagramPost
    posts = InstagramPost.query.order_by(InstagramPost.timestamp.desc()).all()
    return [_post_to_dict(p) for p in posts]


def find_instagram_post(ig_id):
    from models.sql_models import InstagramPost
    p = db.session.get(InstagramPost, ig_id)
    return _post_to_dict(p) if p else None


def delete_instagram_post(ig_id):
    from models.sql_models import InstagramPost
    p = db.session.get(InstagramPost, ig_id)
    if p:
        db.session.delete(p)
        db.session.commit()


def update_instagram_post(ig_id, updates):
    from models.sql_models import InstagramPost
    p = db.session.get(InstagramPost, ig_id)
    if not p:
        return
    if 'caption' in updates:
        p.caption = updates['caption']
    if 'titol' in updates:
        p.titol = updates['titol']
    if 'media_url' in updates:
        p.media_url = updates['media_url']
    db.session.commit()


# ── Noticia ↔ Instagram link ───────────────────────────────────────────────────

def save_noticia_instagram_link(noticia_id, ig_media_id, permalink=''):
    from models.sql_models import NoticiaInstagramLink
    link = db.session.get(NoticiaInstagramLink, noticia_id)
    if link:
        link.ig_media_id = ig_media_id
        link.permalink = permalink
    else:
        link = NoticiaInstagramLink(noticia_id=noticia_id, ig_media_id=ig_media_id, permalink=permalink)
        db.session.add(link)
    db.session.commit()


def get_noticia_instagram_link(noticia_id):
    from models.sql_models import NoticiaInstagramLink
    link = db.session.get(NoticiaInstagramLink, noticia_id)
    if link:
        return {'_id': link.noticia_id, 'ig_media_id': link.ig_media_id, 'permalink': link.permalink}
    return None


def find_noticia_instagram_link_by_ig_media_id(ig_media_id):
    from models.sql_models import NoticiaInstagramLink
    link = NoticiaInstagramLink.query.filter_by(ig_media_id=ig_media_id).first()
    if link:
        return {'_id': link.noticia_id, 'ig_media_id': link.ig_media_id, 'permalink': link.permalink}
    return None


def get_all_linked_ig_media_ids():
    from models.sql_models import NoticiaInstagramLink
    return {link.ig_media_id for link in NoticiaInstagramLink.query.all()}


def delete_noticia_instagram_link(noticia_id):
    from models.sql_models import NoticiaInstagramLink
    link = db.session.get(NoticiaInstagramLink, noticia_id)
    if link:
        db.session.delete(link)
        db.session.commit()


# ── Analytics (queries SQL agregades) ─────────────────────────────────────────

def generate_noticies_analytics(noticies):
    return len(noticies)


def generate_socis_analytics(socis):
    return len(socis)


def generate_donacions_analytics(donacions):
    return len(donacions)


def get_noticies_stats():
    from models.sql_models import Noticia
    noticies = Noticia.query.all()
    total = len(noticies)

    mes_counter = Counter()
    for n in noticies:
        if n.data_publicacio:
            dp = n.data_publicacio
            mes_counter[f"{dp.year}-{dp.month:02d}"] += 1
    per_mes = [{'_id': k, 'total': v} for k, v in sorted(mes_counter.items())[-12:]]

    origen_counter = Counter(n.origen for n in noticies)
    per_origen = [{'_id': k, 'total': v} for k, v in origen_counter.most_common()]

    cat_counter = Counter()
    for n in noticies:
        for c in n.categories:
            cat_counter[c.nom] += 1
    per_categoria = [{'_id': k, 'total': v} for k, v in cat_counter.most_common(8)]

    return {'total': total, 'per_mes': per_mes, 'per_origen': per_origen, 'per_categoria': per_categoria}


def get_socis_stats():
    from models.sql_models import Soci
    socis = Soci.query.all()
    total = len(socis)
    actius = sum(1 for s in socis if s.data_baixa is None)
    quota_anual = round(sum(float(s.quota_anual) for s in socis if s.data_baixa is None and s.quota_anual), 2)

    prov_counter = Counter(s.provincia or 'Desconeguda' for s in socis)
    per_provincia = [{'_id': k, 'total': v} for k, v in prov_counter.most_common(8)]

    pag_data = {}
    for s in socis:
        k = s.tipus_pagament
        if k not in pag_data:
            pag_data[k] = {'total': 0, 'quota_total': 0.0}
        pag_data[k]['total'] += 1
        pag_data[k]['quota_total'] += float(s.quota_anual or 0)
    per_pagament = [
        {'_id': k, 'total': v['total'], 'quota_total': round(v['quota_total'], 2)}
        for k, v in sorted(pag_data.items(), key=lambda x: -x[1]['total'])
    ]

    alta_counter = Counter()
    for s in socis:
        if s.data_alta:
            alta_counter[f"{s.data_alta.year}-{s.data_alta.month:02d}"] += 1
    evolucio = [{'_id': k, 'nous': v} for k, v in sorted(alta_counter.items())[-12:]]

    return {
        'total': total, 'actius': actius, 'baixes': total - actius,
        'quota_anual': quota_anual, 'per_provincia': per_provincia,
        'per_pagament': per_pagament, 'evolucio': evolucio,
    }


def get_donacions_stats():
    from models.sql_models import Donacio
    donacions = Donacio.query.all()
    total_import = round(sum(float(d.import_) for d in donacions if d.import_), 2)
    count = len(donacions)
    avg = round(total_import / count, 2) if count else 0

    mes_data = {}
    for d in donacions:
        if d.data:
            k = f"{d.data.year}-{d.data.month:02d}"
            if k not in mes_data:
                mes_data[k] = {'total': 0.0, 'count': 0}
            mes_data[k]['total'] += float(d.import_ or 0)
            mes_data[k]['count'] += 1
    per_mes = [
        {'_id': k, 'total': round(v['total'], 2), 'count': v['count']}
        for k, v in sorted(mes_data.items())[-12:]
    ]

    metode_data = {}
    for d in donacions:
        k = d.metode_pagament
        if k not in metode_data:
            metode_data[k] = {'total': 0.0, 'count': 0}
        metode_data[k]['total'] += float(d.import_ or 0)
        metode_data[k]['count'] += 1
    per_metode = [
        {'_id': k, 'total': round(v['total'], 2), 'count': v['count']}
        for k, v in sorted(metode_data.items(), key=lambda x: -x[1]['total'])
    ]

    return {
        'total_import': total_import, 'count': count, 'avg': avg,
        'per_mes': per_mes, 'per_metode': per_metode,
    }


# ── Instagram sync (polls Meta API, stores in SQL) ────────────────────────────

def sync_instagram_posts():
    from models.sql_models import InstagramPost, InstagramExcluded
    token = os.getenv('META_APP_TOKEN')
    ig_account_id = "17841439282159465"

    excluded_ids = {e.ig_id for e in InstagramExcluded.query.all()}

    media_resp = requests.get(
        f'https://graph.facebook.com/v20.0/{ig_account_id}/media',
        params={
            'fields': 'id,caption,media_url,permalink,timestamp,media_type',
            'access_token': token,
            'limit': 50,
        },
        timeout=15,
    )
    media_data = media_resp.json()

    if 'error' in media_data:
        raise Exception(media_data['error'].get('message', 'Error API de Meta'))

    current_ids = []
    noves = 0
    updated_ig_ids = []

    for post in media_data.get('data', []):
        ig_post_id = post['id']
        if ig_post_id in excluded_ids:
            continue
        current_ids.append(ig_post_id)

        existing = db.session.get(InstagramPost, ig_post_id)
        if existing:
            changed = False
            for field in ('caption', 'media_url', 'permalink', 'timestamp', 'media_type'):
                val = post.get(field)
                if getattr(existing, field) != val:
                    setattr(existing, field, val)
                    changed = True
            if changed:
                db.session.commit()
                updated_ig_ids.append(ig_post_id)
                current_app.logger.info("Sync: post %s actualitzat (editat a Instagram)", ig_post_id)
        else:
            new_post = InstagramPost(
                ig_id=ig_post_id,
                caption=post.get('caption'),
                media_url=post.get('media_url'),
                permalink=post.get('permalink'),
                timestamp=post.get('timestamp'),
                media_type=post.get('media_type'),
            )
            db.session.add(new_post)
            db.session.commit()
            noves += 1

    # Remove posts deleted from Instagram
    if current_ids:
        deleted = InstagramPost.query.filter(
            ~InstagramPost.ig_id.in_(current_ids)
        ).delete(synchronize_session=False)
    else:
        deleted = InstagramPost.query.delete(synchronize_session=False)
    if deleted:
        db.session.commit()
        current_app.logger.info("Sync: %d posts eliminats de la BD (esborrats a Instagram)", deleted)

    total = InstagramPost.query.count()
    return noves, total, updated_ig_ids
