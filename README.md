# AMCTE — Associació Mima el Cor (Terres de l'Ebre)

Web institucional + portal de notícies amb sincronització bidireccional amb Instagram Business.
Projecte escolar **MP0486** · Curs 2025-2026 · Miquel Dieguez.

---

## Stack tècnic

| Capa | Tecnologia |
|---|---|
| Backend | Flask 3.1, SQLAlchemy 2.0, Flask-Limiter |
| Base de dades | PostgreSQL 16 (producció / Docker) · SQLite (dev local) |
| Frontend | Jinja2, Quill.js (editor ric) |
| Servei extern | Meta Graph API v20.0 (Instagram Business) |
| Mail | Flask-Mail (Gmail SMTP) |
| Desplegament | Docker Compose · Gunicorn · Procfile (Heroku/Railway) |

---

## Estructura del projecte

```
Cardiopaties_Congenites/
├── app.py                      # Punt d'entrada Flask + sync IG en thread
├── wsgi.py                     # Entry point per Gunicorn (producció)
├── docker-compose.yml          # Orquestració: PostgreSQL + Flask
├── Procfile                    # Heroku/Railway compat
├── requirements.txt            # Dependències Python
├── get_permanent_token.py      # Utilitat per generar long-lived token Meta
│
├── docker/
│   ├── Dockerfile              # Imatge web (python:3.12-slim, gunicorn)
│   └── entrypoint.sh           # Crea superadmin → arrenca gunicorn
│
├── database/
│   └── sql.py                  # SQLAlchemy connection (DATABASE_URL)
│
├── models/
│   └── sql_models.py           # Tots els models SQLAlchemy
│
├── dao/                        # Capa DAO (Sprint 7) — Data Access Objects
│   ├── base.py                 #   BaseDAO[T] genèric (CRUD + commit/rollback)
│   ├── noticia_dao.py · usuari_dao.py · soci_dao.py · donacio_dao.py
│   ├── subscriptor_dao.py · categoria_dao.py · instagram_dao.py · visita_dao.py
│   └── __init__.py             #   Singletons exportats
│
├── routes/                     # Controllers MVC — només lògica + DAOs
│   ├── public.py               # Pàgines públiques
│   ├── admin.py                # Panell d'administració
│   └── newsletter.py           # Subscripció / baixa newsletter
│
├── services/
│   └── instagram.py            # Lògica de sync amb Meta Graph API + analytics
│
├── utils/
│   ├── extensions.py           # Mail, Limiter (evita imports circulars)
│   ├── email.py                # Templates HTML d'email
│   ├── html.py                 # html_to_text helper
│   └── images.py               # Validació Pillow + optimitzar
│
├── scripts/
│   ├── init_db.py              # db.create_all()
│   └── create_superadmin.py    # Crea l'usuari admin per defecte
│
├── tests/                      # pytest — 67 tests (DAO, routes, models, IG sync)
├── templates/                  # Plantilles Jinja2
├── static/                     # Assets estàtics + uploads d'imatges
├── instance/                   # SQLite local (gitignored)
├── logs/                       # RotatingFileHandler amcte.log (gitignored)
├── backups/                    # SQL dumps via flask backup (gitignored)
└── Documents/                  # Memòries Sprints + ERD + Sprint 7 MVC/DAO
```

---

## Posada en marxa

### Mode 1 — Desenvolupament local (SQLite)

```bash
# 1. Activar venv
source .venv/bin/activate

# 2. Copiar .env d'exemple i omplir credencials
cp .env.example .env
# Edita .env: DATABASE_URL=sqlite:///amcte.db i SUPERADMIN_PASSWORD

# 3. Crear admin per defecte (només la 1a vegada)
python scripts/create_superadmin.py

# 4. Arrencar
python app.py
# → http://localhost:5000
```

### Mode 2 — Docker complet (PostgreSQL)

```bash
# 1. Omplir el .env amb credencials Meta/Mail i SUPERADMIN_PASSWORD (DATABASE_URL es sobreescriu)
cp .env.example .env

# 2. Arrencar tot (web + PostgreSQL)
docker compose up -d --build

# El superadmin es crea automàticament via docker-entrypoint.sh
# → http://localhost:5000
# → PostgreSQL exposat a localhost:5433 (per pgAdmin/DBeaver)
```

Aturar: `docker compose down`. Reset complet: `docker compose down -v`.

---

## Comandes CLI

| Comanda | Acció |
|---|---|
| `pytest -q` | Executa la suite de 67 tests |
| `flask --app app backup` | Dump SQL a `backups/YYYY-MM-DD_HH-MM-SS.sql` |
| `flask --app app weekly-digest` | Envia digest setmanal als subscriptors |
| `flask --app app seed-demo --socis 15 --subs 20 --donacions 10` | Genera dades falses (demo/captures) |
| `curl http://localhost:5000/health` | Healthcheck JSON (BD + status) |

Dins Docker: `docker exec cardiopaties_congenites-web-1 <comanda>`.

---

## Superadmin inicial

| Camp | Valor |
|---|---|
| Usuari | Valor de `SUPERADMIN_USERNAME` (`Miquel Dieguez` per defecte) |
| Email | Valor de `SUPERADMIN_EMAIL` (`miqueldieguez@iesebre.com` per defecte) |
| Contrasenya | Valor de `SUPERADMIN_PASSWORD` al `.env` |

> Login busca per **`username`**, no per email. 
> La contrasenya no es guarda en clar: `scripts/create_superadmin.py` desa un hash segur a la base de dades.

Crear admins addicionals des del panell: **Dashboard → Administradors → + Nou Admin**
(validació mínima: 8 caràcters, una majúscula, un número).

---

## Variables d'entorn (`.env`)

| Variable | Descripció |
|---|---|
| `DATABASE_URL` | `sqlite:///amcte.db` o `postgresql://user:pass@host:5432/db` |
| `SECRET_KEY` | Clau Flask (genera amb `secrets.token_hex(32)`) |
| `FLASK_DEBUG` | `True`/`False` |
| `MAIL_*` | Credencials SMTP (Gmail recomanat amb password d'aplicació) |
| `META_APP_TOKEN` | User Access Token long-lived (60 dies) |

Vegeu `.env.example` per la llista completa.

---

## Integració Instagram

- IG Business Account ID: hardcoded a `services/instagram.py`
- Tokens Meta caduquen cada ~60 dies → renovar amb `get_permanent_token.py`
- Sync automàtic cada 60s (thread daemon a `app.py`)
- Posts esborrats al portal s'afegeixen a `instagram_excluded` perquè el sync no els torni a descarregar

### Limitacions confirmades de Meta API
- **DELETE de posts via API:** no funciona (error -1) → redirigeix a web amb link manual
- **EDIT caption via API:** error `(#10) Application does not have permission` → flash informatiu amb link al post per editar manualment

---

## Seguretat

- `Flask-Limiter` rate limit login: **10/min** per IP
- Headers de seguretat: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`
- Passwords amb `werkzeug.security.generate_password_hash` (scrypt)
- `.env` al `.gitignore`
- XSS prevenit via auto-escape Jinja2 + `bleach`-style sanitització als inputs

---

## Documentació addicional

- `Documents/Sprint7_MVC_DAO.md` — Sprint 7 (MVC + capa DAO) amb 28 captures
- `Documents/captures_sprint7/` — captures de pantalla Sprint 7
- `Documents/SPRINT6_Configuracio_Instagram_API.md` — setup Meta Developers
- `Documents/Document_Implementació.md` — document d'implementació
- `Documents/schema.sql` — esquema BD relacional
- `Documents/ModelERD/` — diagrames ERD

---

## Branques git

- `main` — versió històrica seguint document Sprints (Oracle + ZODB + MongoDB)
- `unify-db` — **branca activa** · BD unificada SQLAlchemy (SQLite/PostgreSQL) + Docker + UI millorada
