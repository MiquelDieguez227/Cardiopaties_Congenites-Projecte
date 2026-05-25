# Sprint 7 — Introducció al patró MVC i components d'accés a dades

**Autor:** Miquel Dieguez Hugué
**Mòdul:** MP0486 — Accés a dades
**Curs:** 2025-2026
**Entrega:** 11 de maig de 2026
**Projecte:** AMCTE — Web de l'Associació Mima el Cor (Cardiopaties Congènites)

---

## 1. Resum

Aquest Sprint adapta el projecte AMCTE al patró **MVC + DAO**. L'arquitectura MVC (Model-Vista-Controlador) ja s'havia consolidat durant Sprints anteriors (Flask + Jinja2 + SQLAlchemy). El que s'ha afegit en aquest Sprint és la **capa DAO** (Data Access Object): un conjunt de classes reutilitzables que aïllen tot l'accés a la base de dades dels controladors.

> **Nota important sobre l'enunciat:** L'enunciat del Sprint 7 planteja DAOs per a **Oracle, ZODB i MongoDB**. A la branca `unify-db` he consolidat tot en una sola BD (SQLAlchemy: SQLite en local, PostgreSQL en Docker), perquè el projecte de l'associació ja unifica les dades en un backend relacional.

---

## 2. Estructura abans del Sprint 7

```
Cardiopaties_Congenites/
├── app.py                          # Application factory + blueprints + CLI
├── database/sql.py                 # SQLAlchemy db = SQLAlchemy()
├── models/sql_models.py            # 13 entitats (Noticia, Soci, Donacio, ...)
├── routes/                         # Controladors
│   ├── public.py                   # Routes públiques (feed, fes-te-soci, donació)
│   ├── admin.py                    # Routes admin (dashboard, CRUD, exports)
│   └── newsletter.py               # Subscripció/baixa newsletter
├── templates/                      # Vistes Jinja2 (HTML)
├── services/instagram.py           # Lògica externa Meta API
└── utils/                          # Helpers (extensions, email, images, html)
```

### Què ja complia MVC

| Component | Implementació | Compleix |
|---|---|---|
| **Model** | `models/sql_models.py` — 13 entitats SQLAlchemy amb relacions, claus foranes, M:N | ✅ |
| **Vista** | `templates/*.html` — plantilles Jinja2 que reben dades del controlador | ✅ |
| **Controlador** | `routes/*.py` — blueprints Flask que processen request → fan lògica → renderitzen vista | ✅ |

### Què NO complia (i s'ha afegit aquest Sprint)

| Component | Problema | Solució Sprint 7 |
|---|---|---|
| **DAO** | Routes accedien directament a `Model.query.filter_by(...)` i `db.session.add/commit/delete` — sense capa intermèdia | Capa `dao/` amb classes que encapsulen totes les operacions de BD |

---

## 3. Estructura després del Sprint 7

```
Cardiopaties_Congenites/
├── app.py
├── database/sql.py
├── models/sql_models.py            ← Model (sense canvis)
├── dao/                            ← NOU: capa DAO
│   ├── __init__.py                 ←   Singletons reutilitzables
│   ├── base.py                     ←   BaseDAO[T] generic (CRUD reutilitzable)
│   ├── noticia_dao.py
│   ├── usuari_dao.py
│   ├── soci_dao.py
│   ├── donacio_dao.py
│   ├── subscriptor_dao.py
│   ├── categoria_dao.py
│   ├── instagram_dao.py            ←   3 DAOs (InstagramPost, Excluded, Link)
│   └── visita_dao.py               ←   3 DAOs (Log, Noticia, Instagram)
├── routes/                         ← Controladors: NOMÉS criden DAOs
│   ├── public.py
│   ├── admin.py
│   └── newsletter.py
├── templates/                      ← Vista (sense canvis funcionals)
├── services/instagram.py
└── utils/
```

### Captura 01 — Estructura carpeta `dao/`

A continuació es mostra l'IDE amb la nova carpeta `dao/` desplegada. Cada fitxer correspon a una entitat (o grup d'entitats relacionades) del model. Aquest és el **component reutilitzable d'accés a dades** .

![Estructura carpeta dao](captures_sprint7/01_estructura_dao.png)

### Captura 02 — Carpeta `routes/` (controladors)

Els controladors MVC. Cap d'aquests fitxers conté ara accés directe a SQLAlchemy — només crides a DAOs.

![Estructura carpeta routes](captures_sprint7/02_estructura_routes.png)

---

## 4. Patró DAO — disseny

### 4.1 `dao/base.py` — BaseDAO genèric

**Classe base concreta** (no una interfície `abc`) amb tipus genèric `T` (`typing.Generic`).
Defineix el CRUD comú ja implementat sobre SQLAlchemy; les DAOs específiques hereten
d'aquesta classe i poden afegir o sobreescriure mètodes quan cal lògica de domini:

```python
from typing import Generic, TypeVar, Type, Optional, List, Any
from database.sql import db

T = TypeVar('T', bound=db.Model)


class BaseDAO(Generic[T]):
    """CRUD genèric sobre un model SQLAlchemy."""

    def __init__(self, model: Type[T]):
        self.model = model

    # Lectura
    def get(self, pk): ...
    def get_or_404(self, pk): ...
    def list_all(self, order_by=None): ...
    def filter_by(self, **kwargs): ...
    def first_by(self, **kwargs): ...
    def count(self): ...
    def exists(self, **kwargs): ...

    # Escriptura
    def add(self, obj, commit=True): ...
    def create(self, commit=True, **fields): ...
    def update(self, obj, commit=True, **fields): ...
    def delete(self, obj, commit=True): ...
    def commit(self): ...
    def rollback(self): ...
```

**Avantatges d'aquest enfocament:**
- Cap DAO repeteix codi CRUD bàsic
- Tipat amb `Generic[T]` → autocompletat correcte a l'IDE
- `commit=False` permet agrupar operacions en una sola transacció
- Les routes no depenen de `Model.query` ni de `db.session` (verificat amb grep)

### 4.4 Tipus de DAO implementat: concret vs interfície `abc`

Al temari del mòdul, el patró DAO sovint es presenta com a **interfície abstracta**
(`abc.ABC` + `@abstractmethod`) amb una o més **implementacions concretes** per motor
(Oracle, ZODB, MongoDB, etc.). En aquest projecte **no s'ha seguit aquesta variant**,
per les raons següents:

| Criteri | Interfície `abc` + implementacions | Implementació actual (`BaseDAO` + subclasses) |
|---|---|---|
| Backends actius a `unify-db` | Té sentit amb diversos motors en paral·lel | Només SQLAlchemy (SQLite / PostgreSQL) |
| Objectiu principal del Sprint | Polimorfia entre BDs | Aïllar SQLAlchemy de les routes |
| Complexitat | Més fitxers i boilerplate | Una capa reutilitzable i provada amb 67 tests |
| Enunciat original (3 BDs) | Tres implementacions per motor | No aplicable: una sola BD activa |
| Branca de treball | `main` (multi-BD històric) | `unify-db` (SQLAlchemy unificat) |

**Què s'ha aconseguit igualment:** totes les consultes i transaccions passen per `dao/`;
els controladors parlen en termes de domini (`soci_dao.by_nif`, `noticia_dao.list_recent`).
Això compleix l'objectiu pràctic del Sprint 7 encara que no hi hagi interfícies abstractes.

**Si en el futur calguessin diversos backends**, el pas natural seria introduir
`INoticiaDAO`, `ISociDAO`, etc. amb `abc`, i moure el codi actual a classes com
`NoticiaDAOSQLAlchemy`, sense modificar les routes (només la injecció a `dao/__init__.py`).

### Captura 03 — Codi de `dao/base.py`

Veure la classe `BaseDAO` real al projecte. Mostra com el patró s'implementa de forma genèrica i reutilitzable.

![Codi BaseDAO](captures_sprint7/03_codi_base_dao.png)

### 4.2 DAOs específics per entitat

Cada DAO hereta `BaseDAO[Model]` i afegeix mètodes adaptats a les necessitats del projecte (queries que abans apareixien duplicades a routes).

**Exemple: `dao/soci_dao.py`**

```python
class SociDAO(BaseDAO[Soci]):
    def __init__(self):
        super().__init__(Soci)

    def by_nif(self, nif): return Soci.query.filter_by(nif=nif).first()
    def by_email(self, email): return Soci.query.filter_by(email=email).first()
    def by_nif_email(self, nif, email): return Soci.query.filter_by(nif=nif, email=email).first()
    def by_token_baixa(self, token): return Soci.query.filter_by(token_baixa=token).first()
    def list_recent_alta(self): return Soci.query.order_by(Soci.data_alta.desc()).all()

    def mark_baixa(self, soci, when=None):
        soci.data_baixa = when or date.today()
        db.session.commit()
        return soci

    def mark_alta(self, soci):
        soci.data_baixa = None
        db.session.commit()
        return soci
```

### Captura 04 — Codi de `dao/soci_dao.py`

Exemple d'un DAO específic amb mètodes propis del domini (`by_nif`, `mark_baixa`, etc.).

![Codi SociDAO](captures_sprint7/04_codi_soci_dao.png)

**Resta de DAOs implementades:**

| Fitxer | Classe | Mètodes específics |
|---|---|---|
| `noticia_dao.py` | `NoticiaDAO` | `list_recent`, `list_by_categoria_nom`, `list_with_relations` (joinedload), `set_categories` |
| `usuari_dao.py` | `UsuariDAO` | `by_username`, `by_email`, `list_ordered` |
| `soci_dao.py` | `SociDAO` | `by_nif`, `by_email`, `by_nif_email`, `by_token_baixa`, `mark_baixa`, `mark_alta` |
| `donacio_dao.py` | `DonacioDAO` | `list_recent` |
| `subscriptor_dao.py` | `SubscriptorDAO` | `by_email`, `create_with_token` |
| `categoria_dao.py` | `CategoriaDAO` | `list_sorted`, `find_case_insensitive`, `by_ids` |
| `instagram_dao.py` | `InstagramPostDAO`, `InstagramExcludedDAO`, `NoticiaInstagramLinkDAO` | `add_if_missing` |
| `visita_dao.py` | `VisitaLogDAO`, `VisitaNoticiaDAO`, `VisitaInstagramDAO` | `log(target_type, id)`, `increment(id)`, `since(dt)` |

### 4.3 `dao/__init__.py` — singletons reutilitzables

Per evitar instanciar DAOs a cada route, exportem **instàncies úniques**:

```python
from .noticia_dao import NoticiaDAO
from .soci_dao import SociDAO
# ...

noticia_dao = NoticiaDAO()
soci_dao = SociDAO()
usuari_dao = UsuariDAO()
# ...
```

Així els controladors només importen els singletons:

```python
from dao import noticia_dao, soci_dao, subscriptor_dao
```

### Captura 05 — Codi de `dao/__init__.py`

Singletons exportats. Aquest punt centralitza la creació d'instàncies DAO.

![Codi __init__.py amb singletons](captures_sprint7/05_codi_init_dao.png)

---

## 5. Refactor dels controladors

### 5.1 Abans (accés directe al model)

```python
from models.sql_models import Usuari, Noticia, Soci
from database.sql import db

@bp.route('/login', methods=['GET', 'POST'])
def login():
    user = Usuari.query.filter_by(username=username).first()
    ...

@bp.route('/noticies/nova', methods=['POST'])
def nova_noticia():
    nova = Noticia(titol=titol, contingut=contingut, ...)
    if cat_ids:
        nova.categories = Categoria.query.filter(Categoria.id.in_(cat_ids)).all()
    db.session.add(nova)
    db.session.commit()

@bp.route('/socis/baixa/<int:id>')
def admin_soci_baixa(id):
    soci = db.get_or_404(Soci, id)
    soci.data_baixa = date.today()
    db.session.commit()
```

**Problemes:**
- El controlador coneix l'ORM (`.query`, `.filter_by`, `db.session.add`)
- Duplicació: la mateixa query apareixia a múltiples routes
- Difícil testar — necessites BD per cada test
- Si canvia el backend, has de tocar **totes** les routes

### 5.2 Després (DAO)

```python
from dao import (
    noticia_dao, usuari_dao, soci_dao, donacio_dao, subscriptor_dao,
    categoria_dao, instagram_post_dao, instagram_excluded_dao,
    visita_noticia_dao, visita_instagram_dao, visita_log_dao,
)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    user = usuari_dao.by_username(username)
    ...

@bp.route('/noticies/nova', methods=['POST'])
def nova_noticia():
    nova = noticia_dao.create(
        commit=False,
        titol=titol, contingut=contingut, ...
    )
    noticia_dao.set_categories(nova, cat_ids, commit=False)
    noticia_dao.commit()

@bp.route('/socis/baixa/<int:id>')
def admin_soci_baixa(id):
    soci = soci_dao.get_or_404(id)
    soci_dao.mark_baixa(soci)
```

**Beneficis:**
- El controlador parla un llenguatge **del domini** (`soci_dao.mark_baixa`)
- Reutilització: `soci_dao.by_nif(nif)` es crida des de routes diferents
- Testabilitat: pots mockar `soci_dao` sense tocar BD

### Captura 06 — Controlador `login()` usant DAO

Mostra la funció `login()` real al projecte cridant `usuari_dao.by_username()`. Cap accés directe a `Usuari.query`.

![Route login amb DAO](captures_sprint7/06_route_login.png)

### Captura 07 — Controlador `nova_noticia()` usant DAO

Mostra la funció `nova_noticia()` amb crides a `noticia_dao.create()`, `noticia_dao.set_categories()` i `noticia_dao.commit()`. Cap `db.session.add()` ni `db.session.commit()`.

![Route nova_noticia amb DAO](captures_sprint7/07_route_nova_noticia.png)

### Captura 08 — Controlador baixa de soci usant DAO

Funció `admin_soci_baixa()` reduïda a dues línies amb el DAO.

![Route admin_soci_baixa amb DAO](captures_sprint7/08_route_soci_baixa.png)

### Captura 09 — `routes/newsletter.py` complet

Fitxer sencer del blueprint newsletter. Tots els accessos passen per `subscriptor_dao`.

![Route newsletter amb DAO](captures_sprint7/09_route_newsletter.png)

### 5.3 Verificació quantitativa

Comanda per comprovar que cap controlador accedeix directament a l'ORM:

```bash
grep -nE "\.query\.|db\.session\.|db\.get_or_404" routes/*.py
```

Resultat esperat: **buit** (cap match).

### Captura 10 — Terminal: grep verifica zero queries directes

Mostra el `grep` sobre `routes/*.py` sense retornar cap línia → confirma que tot accés a BD passa per DAOs.

![Terminal grep zero queries](captures_sprint7/10_grep_no_query.png)

**Resum quantitatiu:**

| Fitxer | Abans (queries directes) | Després |
|---|---:|---:|
| `routes/admin.py` | 38 | 0 |
| `routes/public.py` | 19 | 0 |
| `routes/newsletter.py` | 12 | 0 |
| **Total** | **69** | **0** |

---

## 6. Justificació de parts ja fetes

L'enunciat demana justificar les parts que ja estaven fetes abans del Sprint.

### 6.1 MVC ja existia

- **Model:** `models/sql_models.py` defineix totes les 13 entitats amb SQLAlchemy ORM des de Sprints anteriors. Inclou relacions M:N, FK amb cascade, joins.
- **Vista:** `templates/` conté plantilles Jinja2 que reben dades preparades pel controlador.
- **Controlador:** ja eren blueprints Flask separats per àmbit (`public`, `admin`, `newsletter`).

El que s'ha modificat al Sprint 7 és **el cos** dels controladors per consumir DAOs en lloc d'ORM directe.

### 6.2 BD única a `unify-db`

L'enunciat planteja DAOs per a Oracle + ZODB + MongoDB. Durant els Sprints anteriors vaig **unificar** l'emmagatzematge a SQLAlchemy (branca `unify-db`) per simplificar el manteniment del portal. Per això el Sprint 7 el compleixo amb una sola BD relacional.

L'arquitectura DAO és igualment vàlida per a aquest projecte: el **patró d'aïllament**
queda demostrat (routes → dao → ORM). Si en un futur calgués un backend addicional
(per exemple MongoDB), caldrien **interfícies `abc` i implementacions separades** per
entitat; les routes seguirien cridant el contracte, no SQLAlchemy directament.

### 6.3 Services per a lògica externa

`services/instagram.py` ja existia abans del Sprint 7 i gestiona la integració amb Meta Graph API. Aquesta lògica **no és accés a BD** sinó comunicació amb servei extern, per tant no entra dins la capa DAO. Es manté com a *service layer* separada. Les operacions de BD relacionades amb Instagram (`InstagramPost`, `InstagramExcluded`, `NoticiaInstagramLink`) sí estan exposades com a DAOs.

---

## 7. Avantatges aconseguits amb DAO

| Avantatge | Exemple concret al projecte |
|---|---|
| **Reutilització** | `soci_dao.by_nif(nif)` es crida des de `routes/public.py:fes_te_soci`, `routes/public.py:baixa_soci_solicitud`. Abans hi havia 3 còpies de `Soci.query.filter_by(nif=nif).first()`. |
| **Testabilitat** | Es pot mockar `usuari_dao` per simular escenaris (admin inexistent) sense tocar BD. |
| **Punt únic per validacions/auth** | Tots els accessos a `Usuari` passen per `usuari_dao` → fàcil afegir log d'auditoria o check de rol centralitzat. |
| **Encapsulació transacció** | `noticia_dao.create(commit=False)` + `set_categories(commit=False)` + `commit()` garanteix transacció atòmica. |
| **Llenguatge de domini** | `soci_dao.mark_baixa(soci)` en lloc de `soci.data_baixa = date.today(); db.session.commit()`. Llegible. |
| **Centralització ORM** | Tota consulta SQLAlchemy queda a `dao/*`; les routes no importen `db.session`. Un canvi d'ORM passaria per refactoritzar aquesta carpeta (no és canvi transparent sense `abc`, però el punt d'entrada és únic). |

---

## 8. Seguretat — DAO no és un escut, però ajuda

L'ORM SQLAlchemy ja protegeix contra **SQL Injection** (parametritza queries automàticament). DAO no afegeix seguretat per sí mateixa.

On sí millora la seguretat **indirectament**:

1. **Punt únic d'autorització** — afegir un check de permís al DAO és global. Amb accés directe, l'oblit obre una bretxa.
2. **Sanitització centralitzada** — mai més oblidar escapar HTML o validar input perquè es fa al DAO.
3. **Filtres obligatoris** — el DAO pot forçar filtres (per exemple `data_baixa IS NULL`) per evitar fuites.

Altres mesures (CSRF amb Flask-WTF, rate-limit amb Flask-Limiter, hash de contrasenyes amb werkzeug) ja eren presents abans del Sprint.

---

## 9. Verificació — tests passen

El refactor és **purament estructural** — cap canvi de comportament esperat. Verificat amb la suite de tests existent:

```bash
$ pytest -q
...................................................................      [100%]
67 passed in 8.15s
```

Tots **67 tests** del projecte passen sense modificacions. Cobreixen HTML utilities, routes públiques/admin, categories M:N, models, AJAX endpoints, contacte, newsletter, instagram, exports CSV, visites, etc.

### Captura 11 — Terminal: pytest 67 tests passen

Sortida del comandament `pytest -q` mostrant que els 67 tests passen després del refactor.

![Pytest 67 tests passing](captures_sprint7/11_pytest_67_passen.png)

---

## 10. Demostració funcional de l'aplicació

A continuació es mostra el funcionament de l'aplicació real. Tot el que es veu passa **internament per la capa DAO**.

### Captura 12 — Pàgina de login

Pàgina d'inici de sessió per administradors (`/admin`). Quan l'usuari envia el formulari, el controlador crida `usuari_dao.by_username(username)` per recuperar l'admin i comprovar la contrasenya. Suporta mode clar/fosc amb `localStorage.theme`.

![Login form](captures_sprint7/12_login_form.png)

### Captura 13 — Dashboard admin (vista principal)

Vista principal del panell d'administració després del login. Mostra una llista unificada de notícies (origen web) + posts d'Instagram (origen IG) amb cerca i filtre. El controlador `dashboard()` crida `noticia_dao.list_recent()`, `soci_dao.list_recent_alta()`, `subscriptor_dao.list_all()` i `usuari_dao.list_ordered()` per construir les dades de la vista.

![Dashboard principal](captures_sprint7/13_dashboard_principal.png)

### Captura 14 — Crear nova notícia

Formulari de creació de notícies (`/admin/noticies/nova`). Inclou editor Quill, gestió de categories M:N (creació inline via AJAX), upload d'imatge i opció de publicar simultàniament a Instagram. El submit crida `noticia_dao.create(commit=False)` + `noticia_dao.set_categories(...)` + `noticia_dao.commit()` per garantir transacció atòmica.

![Crear notícia](captures_sprint7/14_crear_noticia_form.png)

### Captura 15 — Flash notificació èxit (auto-dismiss)

Després de crear una notícia, apareix un flash verd "Notícia publicada!" amb botó × manual i auto-dismiss als 5 segons. Aquesta funcionalitat (flash messages amb animació fade-out) s'ha implementat en aquest Sprint per millorar UX.

![Flash success creat](captures_sprint7/15_flash_success.png)

### Captura 16 — Editar notícia existent

Formulari d'edició de notícia (`/admin/noticies/editar/<id>`). El controlador crida `noticia_dao.get_or_404(id)` per recuperar l'entitat. Si la notícia està vinculada a un post d'Instagram, mostra banner d'avís amb enllaç al post.

![Editar notícia](captures_sprint7/16_editar_noticia.png)

### Captura 17 — Pestanya Newsletter del dashboard

Nova funcionalitat afegida durant aquest Sprint: gestió de subscriptors del newsletter directament des del panell admin. Inclou cerca per email i botó "🗑 Baixa" manual per cada subscriptor. El backend usa `subscriptor_dao.list_all()` per llistar i `subscriptor_dao.delete(sub)` per donar de baixa.

![Subscriptors newsletter](captures_sprint7/17_dashboard_subscriptors.png)

### Captura 18 — Cerca en subscriptors filtrant per email

Filtre client (JavaScript) que amaga les files que no coincideixen amb el text introduït al camp de cerca. Si no hi ha cap coincidència, mostra "Cap subscriptor coincideix amb la cerca".

![Subscriptors cercant](captures_sprint7/18_subscriptors_cercant.png)

### Captura 19 — Modal confirmació baixa subscriptor

Modal de confirmació que apareix quan l'admin clica "🗑 Baixa" en un subscriptor. Envia POST a `/admin/newsletter/baixa/<token>` que internament crida `subscriptor_dao.delete(sub)`.

![Modal baixa subscriptor](captures_sprint7/19_modal_baixa_sub.png)

### Captura 20 — Pestanya Socis

Llista de socis amb cerca per nom/NIF i accions per cada fila (baixa, alta, esborrar). Els botons criden routes que usen `soci_dao.mark_baixa()`, `soci_dao.mark_alta()`, `soci_dao.delete()`.

![Pestanya Socis](captures_sprint7/20_dashboard_socis.png)

### Captura 21 — Pestanya Administradors

Llista d'administradors amb opcions de creació i esborrar. Usa `usuari_dao.list_ordered()`, `usuari_dao.delete()` i `usuari_dao.count()` (per evitar esborrar l'últim admin).

![Pestanya Administradors](captures_sprint7/21_dashboard_admins.png)

### Captura 22 — Feed públic (homepage)

Pàgina pública `/` que mostra el feed unificat (notícies web + posts d'Instagram) ordenat cronològicament. El controlador usa `noticia_dao.list_recent()` i la integració amb `services/instagram.py`.

![Feed públic](captures_sprint7/22_feed_public.png)

### Captura 23 — Feed filtrat per categoria

Mateixa pàgina pública amb filtre actiu `?cat=NomCategoria`. El controlador crida `noticia_dao.list_by_categoria_nom(cat)` que executa internament un JOIN sobre la taula M:N `noticia_categoria`.

![Feed filtre categoria](captures_sprint7/23_feed_filtre_cat.png)

### Captura 24 — Detall d'una notícia

Vista pública d'una notícia individual (`/noticia/<id>`). Cada visita es registra via `visita_log_dao.log('noticia', id)` + `visita_noticia_dao.increment(id)` per estadístiques.

![Detall notícia](captures_sprint7/24_noticia_detall.png)

### Captura 25 — Formulari fes-te soci (públic)

Pàgina pública de registre com a soci. Valida NIF, mostra opcions de quota i mètodes de pagament. Submit crida `soci_dao.by_nif(nif)` i `soci_dao.by_email(email)` per detectar duplicats abans de procedir al pagament.

![Fes-te soci](captures_sprint7/25_fes_te_soci.png)

### Captura 26 — Pàgina de donació

Pàgina pública de donació puntual. Crida `donacio_dao.create(...)` per registrar la donació anònima o associada a soci.

![Donació](captures_sprint7/26_donacio.png)

### Captura 27 — Estadístiques admin

Pàgina `/admin/estadistiques` amb gràfics Chart.js de notícies dels darrers 30 dies, distribució de socis, donacions, etc. Usa `noticia_dao.list_with_relations()` (amb `joinedload`), `soci_dao.list_all()`, `donacio_dao.list_all()` i `visita_log_dao.since(fa_30_dies)`.

![Estadístiques](captures_sprint7/27_estadistiques.png)

### Captura 28 — Pàgina de contacte (pública)

Pàgina pública `/contacte` amb formulari (nom, email, missatge). El submit envia **dos correus** via Flask-Mail: confirmació al visitant i avís a l'administrador (`CONTACT_RECIPIENT`). Aquesta route no fa accés a BD — és lògica de servei (email) — per això no apareixen crides DAO. Es mostra com a part de la **demostració funcional** completa del web.

![Pàgina contacte](captures_sprint7/28_contacte.png)

---

## 11. Conclusions

- **Patró MVC + capa d'accés a dades (DAO)** implementat sobre l'arquitectura Flask existent.
- **0 referències directes** a `.query`, `db.session` o `db.get_or_404` a la capa de routes (verificat amb grep).
- **11 DAOs específics** + `BaseDAO` genèric per a 13 entitats del model.
- **67 tests passen** — refactor segur, sense regressions.
- **MVC ja existia** abans del Sprint; el que s'ha afegit és la separació estricta entre Controlador i Model via DAO.
- L'enunciat de Sprint planteja DAOs per a 3 BDs (Oracle/ZODB/MongoDB); el projecte final usa una BD **unificada a SQLAlchemy** (`unify-db`). El DAO és **concret amb herència**, no interfície `abc` — ho explico a l'apartat 4.4 i a la memòria final (Sprint 8).
---
