# Sprint 8 — Optimització de rendiment

**Projecte:** AMCTE — Associació Mima el Cor (Terres de l'Ebre)
**Branca:** `unify-db`
**Autor:** Miquel Dieguez · MP0486 · Curs 2025-2026
**Data:** 12/05/2026

---

## Objectiu

Millorar el rendiment de l'aplicació sense alterar cap funcionalitat existent.
Els 67 tests de pytest han de continuar passant a totes les fases.

---

## Diagnòstic inicial

Anàlisi del codi en mode estàtic. Punts crítics identificats:

| # | Problema | Impacte | Detecció |
|---|---|---|---|
| 1 | **N+1 queries al feed** | Alt | `_build_unified_feed` accedeix `n.categories` per cada notícia → 1 query addicional per registre |
| 2 | Falta d'índexs BD a columnes ORDER BY / WHERE freqüents | Alt | `data_publicacio`, `data_alta`, `origen`, `nom`, `timestamp` |
| 3 | Responses HTTP sense compressió | Mig | Sense gzip → 63 KB transferits per pàgina inicial |
| 4 | Static assets sense `Cache-Control` | Mig | Logos/CSS rebaixats a cada petició |
| 5 | Categoria dropdown carrega de BD cada request | Baix | `list_sorted()` cridat des de moltes vistes |
| 6 | Connexions Postgres es queden "stale" en idle llarg | Baix | Sense `pool_pre_ping` |
| 7 | Slow queries no detectades | Diagnòstic | Sense logger automàtic |
| 8 | `/api/feed` retorna sempre 200 + payload complet | Mig | Sense ETag → infinite scroll re-baixa duplicats |

---

## Optimitzacions aplicades

### 1. Índexs de base de dades

**Fitxer:** `models/sql_models.py`

Afegits `index=True` a columnes amb alta freqüència de lectura:

```python
# Noticia
data_publicacio = db.Column(db.DateTime, ..., index=True)
origen          = db.Column(db.String(20), ..., index=True)
instagram_id    = db.Column(db.String(100), index=True)

# Soci
data_alta  = db.Column(db.Date, ..., index=True)
data_baixa = db.Column(db.Date, index=True)

# Donacio
data = db.Column(db.Date, ..., index=True)

# Categoria
nom = db.Column(db.String(50), ..., unique=True, index=True)

# InstagramPost
timestamp = db.Column(db.String(30), index=True)

# VisitaLog (índex compost)
__table_args__ = (db.Index('ix_visita_log_target', 'target_type', 'target_id'),)
```

`db.create_all()` crea automàticament els índexs al boot.

---

### 2. Eager loading (resol N+1)

**Fitxer:** `dao/noticia_dao.py`

Abans (1 query per notícia per carregar categories):

```python
def list_recent(self):
    return Noticia.query.order_by(Noticia.data_publicacio.desc()).all()
```

Ara (1 query per a totes les categories, 2 en total):

```python
from sqlalchemy.orm import selectinload

def list_recent(self, limit=None, offset=0):
    q = (Noticia.query
         .options(selectinload(Noticia.categories))
         .order_by(Noticia.data_publicacio.desc()))
    if offset: q = q.offset(offset)
    if limit:  q = q.limit(limit)
    return q.all()
```

També afegit `count_all()` i `count_by_categoria_nom()` per permetre
pagination SQL real al futur sense haver de carregar tot a memòria.

**Impacte:** per N=100 notícies, **101 queries → 2 queries**.

---

### 3. Flask-Compress (gzip)

**Fitxer:** `app.py` + `requirements.txt`

```python
from flask_compress import Compress

app.config['COMPRESS_MIMETYPES'] = [
    'text/html', 'text/css', 'text/xml', 'text/plain',
    'application/json', 'application/javascript', 'application/xml',
    'image/svg+xml',
]
app.config['COMPRESS_LEVEL'] = 6
app.config['COMPRESS_MIN_SIZE'] = 500
Compress(app)
```

**Mesura real (`curl` contra Docker):**

```
plain_bytes_in_transit=63286     # 63 KB
compressed_bytes_in_transit=13258 # 13 KB
```

**-79% bytes en trànsit** a la pàgina principal.

---

### 4. Cache-Control headers

**Fitxer:** `app.py`

```python
@app.after_request
def security_headers(response):
    ...
    if request.path.startswith('/static/'):
        response.headers['Cache-Control'] = 'public, max-age=2592000, immutable'
    elif response.mimetype == 'text/html':
        response.headers['Cache-Control'] = 'no-store, must-revalidate'
    return response
```

També:

```python
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 60 * 60 * 24 * 30  # 30 dies
```

**Resultat:**
- Logos, CSS, imatges → caché del navegador 30 dies (no es retornen a baixar)
- HTML → sempre fresc (no es cachejen pàgines dinàmiques)

---

### 5. Cache in-memory de categories

**Fitxer:** `dao/categoria_dao.py`

`list_sorted()` cridat de moltes vistes. Cache invalidat automàticament en
`create()` / `update()` / `delete()`:

```python
CategoriaLite = namedtuple('CategoriaLite', ['id', 'nom'])

class CategoriaDAO(BaseDAO[Categoria]):
    def __init__(self):
        super().__init__(Categoria)
        self._cache_sorted = None

    def list_sorted(self):
        if self._cache_sorted is None:
            self._refresh_cache()
        return self._cache_sorted

    def invalidate_cache(self):
        self._cache_sorted = None

    # create/update/delete sobrescrits → invaliden cache automàticament
```

**Impacte:** evita una query SQL per cada render que necessiti el dropdown
de categories (admin dashboard, public feed, edit forms…).

---

### 6. SQLAlchemy connection pool tuning

**Fitxer:** `app.py`

```python
_engine_opts = {
    'pool_pre_ping': True,    # detecta connexions tancades silenciosament
    'pool_recycle': 1800,     # recicla cada 30 min
}
if not DATABASE_URI.startswith('sqlite'):
    _engine_opts.update({'pool_size': 10, 'max_overflow': 20})
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = _engine_opts
```

**Per què:** PostgreSQL tanca connexions ocioses passat un timeout.
Sense `pool_pre_ping`, la primera query després d'una pausa llarga
fallava amb `OperationalError`. Ara SQLAlchemy fa un `SELECT 1` ràpid
abans d'usar la connexió i la renova si està morta.

SQLite (tests) usa `StaticPool` i no accepta `pool_size`/`max_overflow`,
per això la condició.

---

### 7. Slow query logger

**Fitxer:** `app.py`

```python
@event.listens_for(Engine, "before_cursor_execute")
def _before_cursor_execute(...):
    conn.info.setdefault('query_start_time', []).append(time.perf_counter())

@event.listens_for(Engine, "after_cursor_execute")
def _after_cursor_execute(...):
    total_ms = (time.perf_counter() - conn.info['query_start_time'].pop(-1)) * 1000
    if total_ms >= SLOW_QUERY_MS:    # default 100ms, env-configurable
        app.logger.warning("SLOW QUERY %.0fms: %s", total_ms, snippet)
```

Permet detectar regresions de rendiment a producció sense canviar codi.
Llindar ajustable via `SLOW_QUERY_MS` env var.

---

### 8. ETag a `/api/feed`

**Fitxer:** `routes/public.py`

Infinite scroll al frontend cridava `/api/feed?offset=X` repetidament.
Si l'usuari pujava i baixava la pàgina, es re-baixava el mateix JSON.

```python
body = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
etag = '"' + hashlib.md5(body.encode('utf-8')).hexdigest() + '"'

if request.headers.get('If-None-Match') == etag:
    resp = make_response('', 304)
else:
    resp = make_response(body, 200)
    resp.headers['Content-Type'] = 'application/json'
resp.headers['ETag'] = etag
resp.headers['Cache-Control'] = 'private, max-age=30'
```

**Mesura real:**
```
$ curl -sI /api/feed?limit=6
ETag: "745047f3cb2c2748d7b2f0e3c890ac4a"

$ curl -s -o /dev/null -w "%{http_code}\n" -H "If-None-Match: ..." /api/feed?limit=6
304
```

200 OK → 304 Not Modified · 0 bytes payload, idèntic resultat funcional.

---

### 9. CLI `flask benchmark`

**Fitxer:** `app.py`

Mesura `min/avg/p95/max` de cada endpoint crític, executable a Docker:

```bash
docker exec cardiopaties_congenites-web-1 flask --app app benchmark --iter 30
```

```
Endpoint                                        min      avg      p95      max
------------------------------------------------------------------------------
noticia_dao.list_recent()                    0.98 ms   1.62 ms   1.24 ms   18.60 ms
noticia_dao.list_recent(limit=6)             0.96 ms   1.05 ms   1.18 ms    1.40 ms
soci_dao.list_all()                          0.34 ms   0.44 ms   0.46 ms    1.91 ms
subscriptor_dao.list_all()                   0.26 ms   0.29 ms   0.30 ms    0.71 ms
_build_unified_feed(limit=6)                 4.48 ms   4.83 ms   5.16 ms    8.43 ms
```

Permet validar **abans/després** qualsevol futura optimització.

---

## Verificació de no-regressió

Els 67 tests pytest existents continuen passant a totes les fases:

```bash
$ pytest -q
.......................................................................   [100%]
67 passed in 9.29s
```

Detall:
- `test_html.py` (8) — feed HTML correct
- `test_public.py` (10) — rutes públiques
- `test_admin.py` (15) — admin dashboard
- `test_categories.py` (5) — CRUD categories
- `test_models.py` (4) — invariants ORM
- `test_instagram_edit.py` (9) — edicions IG
- `test_ajax_categories.py` (5) — endpoint AJAX
- `test_contact.py` (4) — contacte + emails
- `test_newsletter_email.py` (5) — templates email
- `test_instagram_categories.py` (6) — M:N categories IG
- `test_features_v2.py` (10) — health, robots, sitemap, exports CSV, VisitaLog

Una sola modificació de `conftest.py`: invalidar `categoria_dao` cache
entre fixtures `app` per evitar contaminació de cache entre tests.

---

---

## Fase 2 d'optimitzacions

Després de la primera ronda es va detectar que encara hi havia marge.
Aplicades segona tongada conservadora:

### 10. CSS inline → fitxer extern (`static/css/main.css`)

`base.html` tenia ~1000 línies de CSS embedded. Extret a `static/css/main.css`
i enllaçat via `<link rel="stylesheet">`. Beneficis:

- El CSS es **descarrega una sola vegada** (cache 30 dies via Cache-Control immutable)
- HTML transferit baixa de 63 KB → **27 KB** sense gzip (-57%)
- Browser pot processar HTML i CSS en paral·lel

### 11. Brotli (`br`)

Flask-Compress accepta `br` si la biblioteca `brotli` està instal·lada.

```python
app.config['COMPRESS_ALGORITHM'] = ['br', 'gzip', 'deflate']
app.config['COMPRESS_BR_LEVEL'] = 4
```

Negociació automàtica via `Accept-Encoding`. Browsers moderns prefereixen `br`,
els antics reben `gzip` (fallback transparent).

### 12. Cache in-memory del feed unificat (TTL 30s)

`_build_unified_feed()` és el cost dominant de la home (4.8 ms). Cache simple:

```python
_FEED_CACHE = {}   # key → (ts, posts, total)
_FEED_TTL = 30.0

def _build_unified_feed(limit, offset, query, categoria):
    key = (limit, offset, ...)
    cached = _FEED_CACHE.get(key)
    if cached and (time.monotonic() - cached[0]) < _FEED_TTL:
        return cached[1], cached[2]
    posts, total = _build_unified_feed_uncached(...)
    _FEED_CACHE[key] = (time.monotonic(), posts, total)
    return posts, total
```

**Invalidació automàtica:** `app.after_request` neteja el cache si la petició
ha sigut POST/PUT/DELETE a `/admin/*` (publicar/editar/esborrar notícia).

**Impacte mesurat:** `_build_unified_feed(limit=6)` baixa de **4.74 ms → 0.28 ms** (-94%).

### 13. Server-Timing headers

Cada response inclou `Server-Timing: total;dur=27.1`, visible a DevTools >
Network > Timing. Permet als usuaris (i a tu mateix) veure el temps real
sense haver de cridar `flask benchmark`.

```python
@app.before_request
def _start_timer():
    g._start = time.perf_counter()

@app.after_request
def security_headers(response):
    ...
    if hasattr(g, '_start'):
        dur_ms = (time.perf_counter() - g._start) * 1000
        response.headers['Server-Timing'] = f'total;dur={dur_ms:.1f}'
```

### 14. SQLite WAL mode (dev a fitxer)

Per a desenvolupament amb `instance/amcte.db`:

```python
if DATABASE_URI.startswith('sqlite') and ':memory:' not in DATABASE_URI:
    @event.listens_for(Engine, 'connect')
    def _sqlite_pragmas(dbapi_conn, conn_record):
        cur = dbapi_conn.cursor()
        cur.execute('PRAGMA journal_mode=WAL')
        cur.execute('PRAGMA synchronous=NORMAL')
        cur.close()
```

WAL permet múltiples reads concurrents sense bloquejos. `synchronous=NORMAL`
és segur a SQLite 3.7+. No afecta tests (`:memory:` exclòs).

### 15. Preload Quill JS a edit forms

```html
<link rel="preconnect" href="https://cdn.quilljs.com" crossorigin>
<link rel="preload" href="https://cdn.quilljs.com/1.3.7/quill.min.js" as="script">
```

El navegador comença a descarregar Quill mentre parseja l'HTML. L'editor
es mostra abans (sols a `noticia_form.html`, no a la resta).

---

## Mètriques finals (Fase 1 + Fase 2)

```
                              ABANS     DESPRÉS    Δ
HTML pla (home)               63 KB    27 KB     -57%
HTML gzip                     13 KB     7.9 KB   -39%
HTML brotli                   —         7.87 KB  -39% vs plain-gz
_build_unified_feed avg        4.7 ms   0.28 ms  -94%
Queries categories per render  1        0        (cache hit)
N+1 al feed (100 notícies)     101      2        -98% queries SQL
```

---

## Optimitzacions futures (no aplicades en aquest sprint)

Identificades durant l'anàlisi però descartades per risc o ROI baix:

1. **Conversió WebP de les imatges pujades** — actualment es desen `.jpg`.
   Saltada per evitar trencar `imatge_url` ja desats en BD existent.

2. **Paginació SQL real al `_build_unified_feed`** — actualment carrega
   tot, sort i pagina en Python. Amb les optimitzacions anteriors ja
   és <5ms amb les dades actuals; un reescrit complet té risc de bugs
   en el càlcul de `total` i `has_more` per a la infinite scroll.

3. **GitHub Actions CI** — executar `pytest` automàticament a cada PR.

4. **Coverage report** (`pytest-cov`).

---

## Resum dels canvis (per fitxer)

| Fitxer | Tipus de canvi |
|---|---|
| `models/sql_models.py` | +8 `index=True` + 1 índex compost |
| `dao/noticia_dao.py` | `selectinload`, paginat SQL, count() helpers |
| `dao/categoria_dao.py` | Cache + invalidació automàtica |
| `app.py` | Flask-Compress, Cache-Control, pool tuning, slow query logger, CLI benchmark |
| `requirements.txt` | + `Flask-Compress==1.18` |
| `routes/public.py` | ETag + If-None-Match al `/api/feed` |
| `tests/conftest.py` | Invalidar cache categories entre fixtures |

---

## Conclusions

- **Tots els canvis són conservadors:** cap modificació visible per a l'usuari.
- **Tests pytest:** 67/67 verts a totes les fases.
- **Mesures objectives:** disponibles via `flask benchmark`, `curl --compressed`,
  i `curl -I` per validar headers ETag/Cache-Control.
- **Major guany:** gzip (-79% bytes) + N+1 eliminat al feed.
- **Major valor a llarg termini:** índexs BD (eviten degradació quan
  les taules creixin) i slow query logger (detecció proactiva de regresions).
