from flask import Flask, jsonify
from flask_compress import Compress
from database.sql import db, DATABASE_URI
from utils.extensions import mail, limiter, csrf
import logging
from logging.handlers import RotatingFileHandler
import secrets
import os
import click
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

_log_fmt = logging.Formatter(
    '[%(asctime)s] %(levelname)s %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s %(name)s: %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S')

if os.getenv('TESTING') != '1':
    _logs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    os.makedirs(_logs_dir, exist_ok=True)
    _file_handler = RotatingFileHandler(
        os.path.join(_logs_dir, 'amcte.log'),
        maxBytes=2 * 1024 * 1024, backupCount=5, encoding='utf-8',
    )
    _file_handler.setFormatter(_log_fmt)
    _file_handler.setLevel(logging.INFO)
    app.logger.addHandler(_file_handler)
    logging.getLogger().addHandler(_file_handler)

app.logger.setLevel(logging.INFO)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(16))
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/uploads')
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
_engine_opts = {
    'pool_pre_ping': True,
    'pool_recycle': 1800,
}
if not DATABASE_URI.startswith('sqlite'):
    _engine_opts.update({'pool_size': 10, 'max_overflow': 20})
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = _engine_opts

app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', '')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', '')
app.config['CONTACT_RECIPIENT'] = os.getenv('CONTACT_RECIPIENT', 'miqueldieguez227@gmail.com')

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 60 * 60 * 24 * 30  # static cache 30 dies
app.config['COMPRESS_MIMETYPES'] = [
    'text/html', 'text/css', 'text/xml', 'text/plain',
    'application/json', 'application/javascript', 'application/xml',
    'image/svg+xml',
]
app.config['COMPRESS_LEVEL'] = 6
app.config['COMPRESS_BR_LEVEL'] = 4         # Brotli (preferent si client suporta)
app.config['COMPRESS_MIN_SIZE'] = 500
app.config['COMPRESS_ALGORITHM'] = ['br', 'gzip', 'deflate']  # ordre preferència
Compress(app)

@app.route('/health')
def health():
    from sqlalchemy import text
    try:
        db.session.execute(text('SELECT 1'))
        return jsonify({'status': 'ok', 'db': 'ok'}), 200
    except Exception as e:
        app.logger.error("Healthcheck BD fallat: %s", e)
        return jsonify({'status': 'error', 'db': str(e)}), 503


@app.before_request
def _start_timer():
    from flask import g
    import time as _t
    g._start = _t.perf_counter()


@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    from flask import g
    import time as _t
    if hasattr(g, '_start'):
        dur_ms = (_t.perf_counter() - g._start) * 1000
        response.headers['Server-Timing'] = f'total;dur={dur_ms:.1f}'
    # Cache long per static; HTML sense cache
    from flask import request
    if request.path.startswith('/static/'):
        response.headers['Cache-Control'] = 'public, max-age=2592000, immutable'
    elif response.mimetype == 'text/html':
        response.headers['Cache-Control'] = 'no-store, must-revalidate'
    # Invalida cache feed si hi ha hagut mutació
    if request.method in ('POST', 'PUT', 'DELETE') and request.path.startswith('/admin'):
        try:
            from routes.public import invalidate_feed_cache
            invalidate_feed_cache()
        except Exception:
            pass
    return response

# Slow query logger (queries > 100ms es registren a logs/amcte.log)
from sqlalchemy import event
from sqlalchemy.engine import Engine
import time as _time

_SLOW_QUERY_MS = float(os.getenv('SLOW_QUERY_MS', '100'))

@event.listens_for(Engine, "before_cursor_execute")
def _before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    conn.info.setdefault('query_start_time', []).append(_time.perf_counter())

@event.listens_for(Engine, "after_cursor_execute")
def _after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    total_ms = (_time.perf_counter() - conn.info['query_start_time'].pop(-1)) * 1000
    if total_ms >= _SLOW_QUERY_MS:
        snippet = ' '.join(statement.split())[:200]
        app.logger.warning("SLOW QUERY %.0fms: %s", total_ms, snippet)

# SQLite WAL mode: read concurrency a dev (sols SQLite a fitxer, no :memory:)
if DATABASE_URI.startswith('sqlite') and ':memory:' not in DATABASE_URI:
    from sqlalchemy.engine import Engine as _SQLEngine
    @event.listens_for(_SQLEngine, 'connect')
    def _sqlite_pragmas(dbapi_conn, conn_record):
        try:
            cur = dbapi_conn.cursor()
            cur.execute('PRAGMA journal_mode=WAL')
            cur.execute('PRAGMA synchronous=NORMAL')
            cur.close()
        except Exception:
            pass

db.init_app(app)
mail.init_app(app)
limiter.init_app(app)
csrf.init_app(app)

from routes.public import bp as public_bp
from routes.admin import bp as admin_bp
from routes.newsletter import bp as newsletter_bp

app.register_blueprint(public_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(newsletter_bp)

with app.app_context():
    try:
        db.create_all()
        app.logger.info("Base de dades inicialitzada correctament.")
    except Exception as e:
        app.logger.error("Error inicialitzant la BD: %s", e)

    try:
        from sqlalchemy import text
        db.session.execute(text(
            "ALTER TABLE noticia ADD COLUMN text_align VARCHAR(10) NOT NULL DEFAULT 'left'"
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()

    try:
        from services.instagram import sync_instagram_posts, find_noticia_instagram_link_by_ig_media_id, find_instagram_post
        from models.sql_models import Noticia
        import threading, time

        def _sync_cross_posted_noticies(updated_ig_ids):
            if not updated_ig_ids:
                return
            with app.app_context():
                try:
                    for ig_id in updated_ig_ids:
                        link = find_noticia_instagram_link_by_ig_media_id(ig_id)
                        if link:
                            post = find_instagram_post(ig_id)
                            if post:
                                noticia = Noticia.query.get(link['_id'])
                                if noticia and noticia.origen == 'instagram':
                                    nou_caption = post.get('caption') or ''
                                    if noticia.contingut != nou_caption:
                                        noticia.contingut = nou_caption
                                        db.session.commit()
                                        app.logger.info("Notícia #%s actualitzada des d'edició a Instagram", link['_id'])
                except Exception as e_inner:
                    app.logger.error("Error sincronitzant noticies cross-postejades: %s", e_inner)

        def _periodic_sync():
            while True:
                try:
                    with app.app_context():
                        noves, total, updated_ig_ids = sync_instagram_posts()
                        app.logger.info("Auto-sync Instagram: %d noves | %d total a BD", noves, total)
                    _sync_cross_posted_noticies(updated_ig_ids)
                except Exception as e:
                    app.logger.error("Auto-sync Instagram fallat: %s", e)
                time.sleep(60)

        if os.getenv('TESTING') != '1':
            threading.Thread(target=_periodic_sync, daemon=True).start()
    except Exception as e:
        app.logger.warning("Instagram sync no iniciat: %s", e)

@app.cli.command('weekly-digest')
def weekly_digest():
    """Envia digest setmanal als subscriptors amb notícies de la setmana."""
    from datetime import datetime, timedelta
    from models.sql_models import Noticia, Subscripcio
    from utils.email import send_email
    from utils.html import html_to_text
    from utils.extensions import mail

    fa_7 = datetime.utcnow() - timedelta(days=7)
    noticies = (Noticia.query
                .filter(Noticia.data_publicacio >= fa_7)
                .order_by(Noticia.data_publicacio.desc())
                .all())

    if not noticies:
        print("No hi ha notícies aquesta setmana. Digest no enviat.")
        return

    subscriptors = Subscripcio.query.all()
    if not subscriptors:
        print("No hi ha subscriptors.")
        return

    from flask import url_for
    enviats = 0
    for sub in subscriptors:
        rows_html = ''
        for n in noticies:
            url = url_for('public.veure_noticia', id=n.id, _external=True)
            preview = html_to_text(n.contingut or '')[:160]
            rows_html += f"""
            <tr><td style="padding:14px 0; border-bottom:1px solid #eee;">
                <a href="{url}" style="color:#d32f2f;text-decoration:none;font-weight:700;font-size:1.05rem;">{n.titol}</a>
                <p style="margin:6px 0 0;color:#64748b;font-size:0.92rem;">{preview}</p>
            </td></tr>"""

        url_baixa = url_for('newsletter.baixa', token=sub.token, _external=True)
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:0;">
          <div style="background:linear-gradient(135deg,#d32f2f,#b91c1c);color:white;padding:24px;text-align:center;border-radius:12px 12px 0 0;">
            <h2 style="margin:0;font-size:1.4rem;">📰 Resum setmanal AMCTE</h2>
            <p style="margin:6px 0 0;font-size:0.85rem;opacity:0.85;">Aquesta setmana: {len(noticies)} notícies</p>
          </div>
          <div style="background:white;padding:24px;border:1px solid #eee;border-top:none;border-radius:0 0 12px 12px;">
            <table style="width:100%;border-collapse:collapse;">{rows_html}</table>
            <p style="margin:24px 0 0;font-size:11px;color:#999;text-align:center;">
              <a href="{url_baixa}" style="color:#999;">Donar-se de baixa</a>
            </p>
          </div>
        </div>"""

        ok = send_email(mail, f'Resum AMCTE: {len(noticies)} novetats aquesta setmana',
                        [sub.email], html)
        if ok:
            enviats += 1

    print(f"Digest enviat a {enviats}/{len(subscriptors)} subscriptors.")


@app.cli.command('backup')
def backup_db():
    """Fa backup de la BD (SQL dump) a backups/YYYY-MM-DD_HH-MM-SS.sql"""
    from datetime import datetime
    backups_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups')
    os.makedirs(backups_dir, exist_ok=True)
    ts = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    out_path = os.path.join(backups_dir, f'{ts}.sql')
    uri = app.config['SQLALCHEMY_DATABASE_URI']

    if uri.startswith('sqlite:///'):
        import sqlite3
        with app.app_context():
            db_path = db.engine.url.database
        conn = sqlite3.connect(db_path)
        with open(out_path, 'w', encoding='utf-8') as f:
            for line in conn.iterdump():
                f.write(line + '\n')
        conn.close()
        print(f'Backup SQLite ({db_path}): {out_path}')
    elif uri.startswith('postgresql://') or uri.startswith('postgres://'):
        import subprocess
        try:
            with open(out_path, 'w', encoding='utf-8') as f:
                subprocess.run(['pg_dump', uri], stdout=f, check=True)
            print(f'Backup PostgreSQL: {out_path}')
        except FileNotFoundError:
            print('pg_dump no instal·lat. Instal·la postgresql-client.')
        except subprocess.CalledProcessError as e:
            print(f'Error pg_dump: {e}')
    else:
        print(f'BD no suportada per backup: {uri}')


@app.cli.command('benchmark')
@click.option('--iter', default=20, help='Iteracions per endpoint')
def benchmark(iter):
    """Mesura latència mitjana dels endpoints crítics."""
    import time
    from routes.public import _build_unified_feed
    from dao import noticia_dao, soci_dao, subscriptor_dao

    def time_call(fn, n):
        ts = []
        for _ in range(n):
            t0 = time.perf_counter()
            fn()
            ts.append((time.perf_counter() - t0) * 1000)
        ts.sort()
        return {
            'min_ms': round(ts[0], 2),
            'avg_ms': round(sum(ts) / len(ts), 2),
            'p95_ms': round(ts[int(len(ts) * 0.95) - 1] if len(ts) >= 20 else ts[-1], 2),
            'max_ms': round(ts[-1], 2),
        }

    targets = {
        'noticia_dao.list_recent()': lambda: noticia_dao.list_recent(),
        'noticia_dao.list_recent(limit=6)': lambda: noticia_dao.list_recent(limit=6),
        'soci_dao.list_all()': lambda: soci_dao.list_all(),
        'subscriptor_dao.list_all()': lambda: subscriptor_dao.list_all(),
        '_build_unified_feed(limit=6)': lambda: _build_unified_feed(limit=6),
    }

    print(f"\n{'Endpoint':<42} {'min':>8} {'avg':>8} {'p95':>8} {'max':>8}")
    print('-' * 78)
    for name, fn in targets.items():
        r = time_call(fn, iter)
        print(f"{name:<42} {r['min_ms']:>6} ms {r['avg_ms']:>6} ms {r['p95_ms']:>6} ms {r['max_ms']:>6} ms")
    print()


@app.cli.command('seed-demo')
@click.option('--socis', default=15, help='Nombre de socis falsos a crear')
@click.option('--subs', default=20, help='Nombre de subscriptors falsos a crear')
@click.option('--donacions', default=10, help='Nombre de donacions falses a crear')
def seed_demo(socis, subs, donacions):
    """Genera socis, subscriptors i donacions falsos per demo/captures."""
    import random
    import uuid as _uuid
    from datetime import date, timedelta
    from models.sql_models import Soci, Subscripcio, Donacio

    NOMS = ['Anna', 'Marc', 'Júlia', 'Pau', 'Laia', 'Pol', 'Carla', 'Marti', 'Berta',
            'Arnau', 'Núria', 'Joan', 'Mireia', 'Roger', 'Aina', 'Pere', 'Clara',
            'Jordi', 'Maria', 'Oriol', 'Helena', 'Sergi', 'Elena', 'Albert', 'Sara']
    COG1 = ['Garcia', 'Martínez', 'López', 'Sánchez', 'Pérez', 'Fernández', 'Vilanova',
            'Puig', 'Roca', 'Soler', 'Roig', 'Bosch', 'Ferrer', 'Vidal', 'Serra']
    COG2 = ['Vives', 'Mas', 'Plana', 'Bonet', 'Riera', 'Pujol', 'Costa', 'Mora',
            'Camps', 'Vila', 'Carbó', 'Casas', 'Domènech', 'Esteve']
    MUNICIPIS = [('43500', 'Tortosa', 'Tarragona'), ('43870', 'Amposta', 'Tarragona'),
                 ('43580', 'Deltebre', 'Tarragona'), ('43560', 'La Sénia', 'Tarragona'),
                 ('43550', 'Alcanar', 'Tarragona'), ('43530', 'Ulldecona', 'Tarragona'),
                 ('43540', 'Sant Carles de la Ràpita', 'Tarragona')]
    METODES = ['transferencia', 'domiciliacio', 'paypal', 'targeta']
    PROFESSIONS = ['Mestre/a', 'Infermer/a', 'Enginyer/a', 'Advocat/da', 'Comerciant',
                   'Administratiu/va', 'Metge/ssa', 'Autònom/a', 'Jubilat/da', 'Estudiant']
    LLETRES_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"

    def gen_nif(used):
        while True:
            num = random.randint(10_000_000, 99_999_999)
            nif = f"{num}{LLETRES_DNI[num % 23]}"
            if nif not in used:
                used.add(nif)
                return nif

    used_nifs = {s.nif for s in db.session.query(Soci.nif).all()}
    used_emails = {s.email for s in db.session.query(Soci.email).all()}
    used_sub_emails = {s.email for s in db.session.query(Subscripcio.email).all()}

    creats_socis = 0
    for i in range(socis):
        nom = random.choice(NOMS)
        c1 = random.choice(COG1)
        c2 = random.choice(COG2)
        email_base = f"{nom.lower()}.{c1.lower()}{random.randint(1, 999)}@exemple.cat"
        if email_base in used_emails:
            continue
        used_emails.add(email_base)
        cp, mun, prov = random.choice(MUNICIPIS)
        metode = random.choice(METODES)
        quota = random.choice([30.0, 50.0, 75.0, 100.0])
        anys_alta = random.randint(0, 1500)
        iban = None
        if metode == 'domiciliacio':
            iban = f"ES{random.randint(10, 99)} {random.randint(1000, 9999)} {random.randint(1000, 9999)} {random.randint(10, 99)} {random.randint(1000000000, 9999999999)}"
        soci = Soci(
            nif=gen_nif(used_nifs),
            nom=nom,
            primer_cognom=c1,
            segon_cognom=c2,
            cognoms=f"{c1} {c2}",
            email=email_base,
            telefon=f"+34 6{random.randint(10000000, 99999999)}",
            data_naixement=date.today() - timedelta(days=random.randint(18 * 365, 75 * 365)),
            professio=random.choice(PROFESSIONS),
            adreca=f"C/ {random.choice(['Major', 'Sant Joan', 'Pau Casals', 'Generalitat'])} {random.randint(1, 200)}",
            codi_postal=cp,
            municipi=mun,
            ciutat=mun,
            provincia=prov,
            pais='Espanya',
            quota_anual=quota,
            tipus_pagament=metode,
            iban=iban,
            data_alta=date.today() - timedelta(days=anys_alta),
            token_baixa=str(_uuid.uuid4()),
        )
        db.session.add(soci)
        creats_socis += 1

    creats_subs = 0
    for i in range(subs):
        nom = random.choice(NOMS).lower()
        cog = random.choice(COG1).lower()
        email = f"{nom}.{cog}{random.randint(1, 9999)}@gmail.com"
        if email in used_sub_emails:
            continue
        used_sub_emails.add(email)
        sub = Subscripcio(token=str(_uuid.uuid4()), email=email)
        db.session.add(sub)
        creats_subs += 1

    creats_don = 0
    for i in range(donacions):
        nom = random.choice(NOMS)
        cog = random.choice(COG1)
        don = Donacio(
            import_=random.choice([10, 20, 25, 50, 100, 200, 500]),
            data=date.today() - timedelta(days=random.randint(0, 365)),
            metode_pagament=random.choice(METODES),
            nom_donant=f"{nom} {cog}",
            email_donant=f"{nom.lower()}.{cog.lower()}{random.randint(1, 999)}@exemple.cat",
        )
        db.session.add(don)
        creats_don += 1

    db.session.commit()
    print(f"Creats: {creats_socis} socis, {creats_subs} subscriptors, {creats_don} donacions.")


if __name__ == '__main__':
    debug = os.getenv('FLASK_DEBUG', 'False') == 'True'
    app.run(debug=debug, use_reloader=False)
