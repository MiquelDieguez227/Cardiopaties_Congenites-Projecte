# Memòria final del projecte

## AMCTE — Associació Mima el Cor Terres de l'Ebre

**Mòdul:** MP0486 — Accés a dades  
**Curs:** 2025-2026  
**Alumne:** Miquel Dieguez  
**Projecte:** Portal web AMCTE / Cardiopaties Congènites  
**Branca de treball:** `unify-db`  
**Entrega:** Sprint 8 — Documentació final  

---

## 1. Introducció

Aquest document recull l'estat final del projecte desenvolupat per al mòdul
MP0486. El projecte consisteix en una aplicació web per a l'associació
**AMCTE — Associació Mima el Cor Terres de l'Ebre**, orientada a informar
sobre activitats de l'associació, gestionar notícies, socis, donacions,
subscripcions al newsletter i integrar contingut provinent d'Instagram.

L'aplicació s'ha construït amb **Python i Flask**, utilitzant **SQLAlchemy**
com a ORM, plantilles **Jinja2** per a la capa de vista, una arquitectura
organitzada amb **MVC + DAO**, i una base de dades relacional que en aquesta
branca final queda unificada.

L'entrega final del Sprint 8 no inclou presentació oral; l'objectiu d'aquesta
fase és deixar una **documentació detallada i coherent** del projecte, de les
decisions tècniques, de l'arquitectura, de les funcionalitats implementades i
de les optimitzacions aplicades.

---

## 2. Objectius del projecte

L'objectiu principal és desenvolupar una aplicació web útil per a una
associació real o simulada, aplicant els continguts del mòdul d'accés a dades.
El portal dona resposta a necessitats públiques i internes:

- Mostrar notícies i publicacions de l'associació.
- Integrar el contingut d'Instagram dins del portal.
- Permetre que una persona es faci sòcia.
- Permetre donacions puntuals.
- Gestionar subscriptors del newsletter.
- Disposar d'un panell d'administració privat.
- Registrar visites i generar estadístiques.
- Treballar amb una arquitectura clara, separant models, vistes, controladors,
  serveis i accés a dades.

També s'ha buscat que l'aplicació sigui fàcil de desplegar, mantenir i provar.
Per això s'ha incorporat Docker, tests automatitzats, comandes CLI i una capa
DAO que centralitza l'accés a la base de dades.

---

## 3. Tecnologies utilitzades

| Àmbit | Tecnologia |
|---|---|
| Llenguatge | Python |
| Framework web | Flask 3.1 |
| ORM | SQLAlchemy 2.0 + Flask-SQLAlchemy |
| Base de dades local | SQLite |
| Base de dades Docker / producció | PostgreSQL 16 |
| Plantilles | Jinja2 |
| Frontend | HTML, CSS, JavaScript, Quill.js |
| Email | Flask-Mail |
| Seguretat | Flask-WTF CSRF, Flask-Limiter, hashes de Werkzeug |
| Compressió | Flask-Compress, gzip, Brotli |
| API externa | Meta Graph API / Instagram Business |
| Tests | pytest |
| Desplegament | Docker Compose, Gunicorn, Procfile |

---

## 4. Decisió important: base de dades unificada

L'enunciat general del mòdul planteja diferents fases amb Oracle, ZODB i
MongoDB. Durant el desenvolupament del projecte s'ha treballat sobre la branca
`unify-db`, que consolida la persistència en una sola capa relacional amb
SQLAlchemy.

En aquesta branca:

- En desenvolupament local i tests es pot usar SQLite.
- En Docker s'usa PostgreSQL 16.
- L'accés a dades es fa a través de SQLAlchemy i la capa DAO.
- La configuració depèn de la variable `DATABASE_URL`.

Aquesta decisió redueix complexitat, evita duplicació de dades entre diferents
motors i fa més mantenible el projecte final. El patró MVC + DAO s'aplica sobre
aquesta base de dades unificada, tal com es documenta al Sprint 7.

Per tant, en aquesta memòria final no es presenta Oracle, ZODB i MongoDB com a
backends actius de la branca final. Es presenta la solució real implementada:
**SQLAlchemy amb SQLite/PostgreSQL i arquitectura DAO**.

### 4.1 Funcionament de MongoDB a la branca `main`

Tot i que la branca final és `unify-db`, la branca `main` es conserva com a
referència històrica del desenvolupament multi-base de dades. En aquella versió,
MongoDB s'utilitzava com a base de dades documental per guardar i consultar
informació relacionada amb Instagram i amb estadístiques derivades de dades SQL.

La connexió es feia des de `database/mongo.py` mitjançant PyMongo:

```python
mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
db_name = os.getenv('MONGO_DB_NAME', 'amcte')
_mongo_client = MongoClient(mongo_uri)
_mongo_db = _mongo_client[db_name]
```

Per defecte, l'aplicació intentava connectar-se a un MongoDB local al port
`27017`, i el nom de la base de dades era `amcte`. Aquest comportament es podia
canviar amb les variables d'entorn `MONGO_URI` i `MONGO_DB_NAME`.

Les col·leccions principals de MongoDB a `main` eren:

| Col·lecció | Ús |
|---|---|
| `instagram_posts` | Caché local de publicacions llegides des de la Meta Graph API |
| `noticia_instagram` | Relació entre una notícia del portal i el post publicat a Instagram |
| `noticies_analytics` | Documents preparats per consultar estadístiques de notícies |
| `socis_analytics` | Documents preparats per consultar estadístiques de socis |
| `donacions_analytics` | Documents preparats per consultar estadístiques de donacions |

El flux principal era la sincronització d'Instagram. La funció
`sync_instagram_posts()` consultava la Meta Graph API, llegia els últims posts
del compte d'Instagram i els guardava a la col·lecció `instagram_posts`. Cada
post es guardava amb l'identificador d'Instagram com a `_id`, de manera que
MongoDB podia actualitzar-lo si ja existia o inserir-lo si era nou:

```python
coll.update_one(
    {'_id': ig_id_post},
    {'$set': update_fields},
    upsert=True
)
```

Aquesta sincronització també eliminava de MongoDB els posts que ja no existien
a Instagram. Això feia que MongoDB funcionés com una còpia local actualitzada
del contingut d'Instagram, útil per no dependre de l'API externa en cada càrrega
del portal.

MongoDB també servia per evitar duplicats entre el portal i Instagram. Quan una
notícia creada al portal es publicava també a Instagram, es guardava un document
a `noticia_instagram` amb l'identificador SQL de la notícia i l'identificador del
post d'Instagram:

```json
{
  "_id": 5,
  "ig_media_id": "18206559967332979",
  "permalink": "https://www.instagram.com/p/..."
}
```

Després, el feed públic combinava notícies del portal i posts d'Instagram. Si un
post d'Instagram ja estava vinculat a una notícia del portal, s'ocultava del
feed com a post independent per no mostrar el mateix contingut dues vegades.

Finalment, MongoDB també es feia servir com a magatzem de dades preparades per a
estadístiques. Algunes funcions convertien objectes SQL, com notícies, socis o
donacions, en documents desnormalitzats dins de MongoDB. Sobre aquestes
col·leccions es feien agregacions amb `$group`, `$sort`, `$sum` o `$avg` per
obtenir totals per mes, origen, categoria, província, tipus de pagament o import
de donacions.

En resum, a `main` MongoDB no substituïa la base de dades relacional, sinó que
complementava el sistema: guardava contingut extern d'Instagram, mantenia
vincles entre publicacions i notícies, facilitava el feed unificat i permetia
consultes estadístiques documentals. A `unify-db` aquesta complexitat es va
eliminar i es va portar la persistència a una sola capa SQLAlchemy.

---

## 5. Estructura del projecte

L'estructura principal del projecte és:

```text
Cardiopaties_Congenites/
├── app.py
├── wsgi.py
├── docker-compose.yml
├── Procfile
├── requirements.txt
├── database/
│   └── sql.py
├── models/
│   └── sql_models.py
├── dao/
│   ├── base.py
│   ├── noticia_dao.py
│   ├── usuari_dao.py
│   ├── soci_dao.py
│   ├── donacio_dao.py
│   ├── subscriptor_dao.py
│   ├── categoria_dao.py
│   ├── instagram_dao.py
│   └── visita_dao.py
├── routes/
│   ├── public.py
│   ├── admin.py
│   └── newsletter.py
├── services/
│   └── instagram.py
├── utils/
│   ├── email.py
│   ├── extensions.py
│   ├── html.py
│   └── images.py
├── templates/
├── static/
├── tests/
├── scripts/
└── Documents/
```

Els fitxers més importants són:

- `app.py`: configura Flask, extensions, blueprints, headers, compressió,
  logs, sincronització d'Instagram i comandes CLI.
- `models/sql_models.py`: defineix totes les entitats SQLAlchemy.
- `dao/`: encapsula l'accés a dades.
- `routes/`: conté els controladors Flask.
- `services/instagram.py`: integra la lògica de Meta Graph API i analítica.
- `templates/`: defineix les vistes HTML.
- `tests/`: conté la suite de proves automatitzades.
- `docker-compose.yml`: arrenca l'aplicació amb PostgreSQL.

---

## 6. Arquitectura MVC + DAO

El projecte segueix una organització basada en **Model - Vista - Controlador**,
amb una capa DAO afegida per separar l'accés a dades dels controladors.

### 6.1 Model

El model està definit a `models/sql_models.py`. Cada classe representa una
taula o entitat de domini. SQLAlchemy s'encarrega del mapatge objecte-relacional.

Les entitats principals són:

| Model | Finalitat |
|---|---|
| `Usuari` | Administradors del panell privat |
| `Categoria` | Categories de notícies i posts d'Instagram |
| `Noticia` | Notícies creades des del portal |
| `Soci` | Persones registrades com a sòcies |
| `Donacio` | Donacions puntuals |
| `Subscripcio` | Subscriptors del newsletter |
| `InstagramPost` | Posts importats d'Instagram |
| `InstagramExcluded` | Posts d'Instagram exclosos del portal |
| `NoticiaInstagramLink` | Relació entre notícia web i post d'Instagram |
| `VisitaLog` | Registre de visites |
| `VisitaNoticia` | Comptador de visites de notícies |
| `VisitaInstagram` | Comptador de visites de posts d'Instagram |

També hi ha dues relacions molts-a-molts:

- `noticia_categoria`
- `instagram_categoria`

### 6.2 Vista

La vista està formada per plantilles Jinja2 dins la carpeta `templates/`.
Aquestes plantilles generen les pàgines públiques, el dashboard d'administració,
els formularis, el detall de notícies, les pantalles de pagament i les pàgines
legals.

Les plantilles no accedeixen directament a la base de dades. Reben les dades ja
preparades des dels controladors.

### 6.3 Controlador

Els controladors són blueprints Flask dins `routes/`:

- `routes/public.py`: part pública del portal.
- `routes/admin.py`: panell privat d'administració.
- `routes/newsletter.py`: alta i baixa del newsletter.

Els controladors processen peticions HTTP, validen formularis, criden DAOs o
serveis i finalment retornen una resposta HTML, JSON o redirecció.

### 6.4 DAO

La carpeta `dao/` conté la capa **Data Access Object**. Aquesta capa és la que
coneix l'ORM i centralitza les consultes.

La classe `BaseDAO` és una **classe base concreta** amb tipus genèric
(`Generic[T]`), no una interfície abstracta del mòdul `abc`. Ofereix operacions
comunes ja implementades sobre SQLAlchemy:

- obtenir per id
- obtenir o retornar 404
- llistar
- filtrar
- crear
- actualitzar
- esborrar
- commit i rollback

Les DAOs específiques (`NoticiaDAO`, `SociDAO`, etc.) hereten `BaseDAO` i
afegeixen mètodes del domini. Per exemple:

- `soci_dao.by_nif(nif)`
- `soci_dao.mark_baixa(soci)`
- `noticia_dao.list_recent()`
- `noticia_dao.set_categories(noticia, cat_ids)`
- `categoria_dao.find_case_insensitive(nom)`

A `dao/__init__.py` s'exporten **singletons** (`noticia_dao`, `soci_dao`, …)
que les routes importen directament. Un grep sobre `routes/` confirma que no hi
ha crides a `Model.query` ni a `db.session` als controladors.

### 6.5 Decisió de disseny: per què DAO concret i no interfície `abc`

Al mòdul MP0486 el patró DAO s'associa sovint a **interfícies abstractes**
(`abc.ABC` + `@abstractmethod`) i a **implementacions diferents** per motor de
dades (Oracle, ZODB, MongoDB). Al meu projecte, a la branca `unify-db`, he optat
per una altra variant: classes concretes amb una base compartida.

**Què hi ha al codi**

- Classes que hereten `BaseDAO[T]` i encapsulen SQLAlchemy.
- No hi ha `abc`, `ABC` ni `@abstractmethod` al projecte.
- Una sola implementació real: SQLAlchemy sobre SQLite (local/tests) o
  PostgreSQL (Docker).

**Per què he triat aquest enfocament**

1. **Objectiu del Sprint 7:** abans del refactor, les routes feien `Model.query`
   i `db.session` directament. Després, tot passa per `dao/`. L'aïllament entre
   controlador i persistència és el que buscava, i ho he comprovat amb la suite de
   pytest (67 tests).

2. **Branca `unify-db`:** he consolidat la persistència en una única BD
   relacional. No mantinc tres backends en paral·lel, així que no necessito
   polimorfia amb interfícies i diverses implementacions per entitat.

3. **Pràctica habitual en Python/Flask:** amb un sol ORM, sovint es fa servir una
   capa tipus *repository* o DAO concret amb codi compartit a la base, en lloc de
   definir contractes abstractes sense una segona implementació real.

4. **Estabilitat del projecte:** reescriure tota la carpeta `dao/` només per
   encaixar amb `abc` no m'aportaria funcionalitat nova; canviaria la forma del
   patró amb risc de regressions en un codi que ja funciona i està provat.

**Relació amb el patró del temari**

- El model amb `abc` té sentit quan cal **canviar de backend** sense tocar la
  lògica de negoci.
- El meu DAO està **acoblat a SQLAlchemy**: no és independència total de l'ORM,
  sinó **centralització** de tot l'accés a dades a `dao/*`.

**Evolució futura**

Si tornés a treballar amb diversos motors (com a la branca històrica `main`),
definiría `INoticiaDAO`, `ISociDAO`, etc., mouria el codi actual a classes com
`NoticiaDAOSQLAlchemy` i afegiria implementacions per a cada motor. Les routes
seguiran cridant el mateix contracte; només canviaria la injecció a
`dao/__init__.py`.

Al document `Documents/Sprint7_MVC_DAO.md` (apartat 4.4) hi ha el mateix criteri
amb més detall i captures del codi.

---

## 7. Base de dades

La base de dades es configura a `database/sql.py`:

```python
DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///amcte.db')
db = SQLAlchemy()
```

Si no es defineix `DATABASE_URL`, el projecte pot treballar amb SQLite. En
Docker, `docker-compose.yml` força PostgreSQL:

```text
postgresql://amcte:amcte1234@db:5432/amcte
```

### 7.1 PostgreSQL amb Docker

El fitxer `docker-compose.yml` defineix dos serveis:

| Servei | Funció |
|---|---|
| `db` | PostgreSQL 16 |
| `web` | Aplicació Flask amb Gunicorn |

PostgreSQL queda exposat al port local `5433`, i l'aplicació Flask al port
`5000`. També es defineixen volums per conservar dades de PostgreSQL i fitxers
pujats.

### 7.2 Índexs

Durant l'optimització del Sprint 8 s'han afegit índexs a camps usats sovint en
filtres, ordenacions o cerques:

- `Noticia.data_publicacio`
- `Noticia.origen`
- `Noticia.instagram_id`
- `Categoria.nom`
- `Soci.data_alta`
- `Soci.data_baixa`
- `Donacio.data`
- `InstagramPost.timestamp`
- `VisitaLog.ts`
- índex compost `ix_visita_log_target`

Aquests índexs ajuden a mantenir el rendiment quan creixin les dades.

---

## 8. Funcionalitats públiques

La part pública està implementada principalment a `routes/public.py`.

### 8.1 Pàgina inicial i feed unificat

La pàgina inicial mostra un feed que combina:

- notícies creades des del portal
- posts importats d'Instagram

Aquest feed s'ordena per data i pot filtrar-se per categoria. També disposa
d'un endpoint JSON, `/api/feed`, usat per la càrrega incremental.

### 8.2 Notícies

Les notícies tenen:

- títol
- contingut HTML
- imatge
- categories
- data de publicació
- autor
- comptador de visites
- possible enllaç amb Instagram

La ruta `/noticia/<id>` mostra el detall d'una notícia i registra la visita.

### 8.3 Posts d'Instagram

Els posts importats d'Instagram poden aparèixer al feed públic. La ruta
`/publicacio/instagram/<ig_id>` mostra el detall d'un post i també registra
visites.

### 8.4 Fer-se soci

La ruta `/fes-te-soci` permet emplenar un formulari de registre com a soci.
Inclou validació de NIF, comprovació de duplicats i selecció de quota i mètode
de pagament.

### 8.5 Pagaments

El flux de pagament té rutes separades:

- `/pagament`
- `/pagament/confirmar`
- `/pagament/confirmat`

El sistema guarda la informació necessària per registrar el soci o la donació
segons el flux iniciat.

### 8.6 Baixa de soci

La baixa de soci funciona mitjançant token:

- `/soci/baixa/<token>`
- `/baixa-soci`

Això evita haver d'exposar identificadors sensibles directament.

### 8.7 Donacions

La ruta `/donacio` permet registrar donacions puntuals. Les donacions poden
tenir nom, email, import i mètode de pagament.

### 8.8 Contacte

La ruta `/contacte` mostra un formulari públic. Quan s'envia, el sistema envia:

- un correu de confirmació al visitant
- un correu d'avís a l'administrador, si hi ha destinatari configurat

### 8.9 SEO bàsic

S'han implementat:

- `/robots.txt`
- `/sitemap.xml`

Aquests endpoints ajuden a descriure les pàgines públiques indexables.

---

## 9. Funcionalitats d'administració

La part privada està implementada a `routes/admin.py`.

### 9.1 Login i sessió

L'accés d'administració es fa per `/admin`. Les contrasenyes es comproven amb
hash segur de Werkzeug. El login té protecció de rate limit amb Flask-Limiter.

### 9.2 Dashboard

El dashboard mostra una vista de gestió amb notícies, posts d'Instagram,
categories, socis, subscriptors, administradors i altres dades de control.

### 9.3 Gestió de notícies

L'administrador pot:

- crear notícies
- editar notícies
- esborrar notícies
- pujar imatges
- assignar categories
- utilitzar l'editor ric Quill.js
- vincular o publicar contingut a Instagram quan és possible

Les rutes principals són:

- `/admin/noticies/nova`
- `/admin/noticies/editar/<id>`
- `/admin/noticies/esborrar/<id>`

### 9.4 Gestió de categories

Les categories poden crear-se des del panell i també mitjançant AJAX des del
formulari de notícia. Es comproven duplicats sense distingir majúscules i
minúscules.

### 9.5 Gestió de newsletter

El panell permet veure i donar de baixa subscriptors. També existeix una comanda
CLI per enviar un resum setmanal.

### 9.6 Gestió de socis

L'administrador pot:

- veure socis
- marcar baixa
- tornar a marcar alta
- esborrar registres

Les accions passen per `soci_dao`.

### 9.7 Gestió d'administradors

Es poden crear nous usuaris administradors i esborrar-los. El sistema evita
eliminar l'últim administrador.

### 9.8 Exports CSV

El panell disposa d'exports:

- `/admin/export/socis.csv`
- `/admin/export/donacions.csv`
- `/admin/export/visites.csv`

Aquests fitxers permeten extreure dades en format reutilitzable.

### 9.9 Estadístiques

La ruta `/admin/estadistiques` mostra dades agregades i gràfiques del projecte:

- evolució de notícies
- socis
- donacions
- visites
- activitat recent

---

## 10. Integració amb Instagram

La integració amb Instagram està documentada a
`Documents/SPRINT6_Configuracio_Instagram_API.md` i implementada sobretot a
`services/instagram.py`.

Per funcionar, cal:

- compte d'Instagram professional
- pàgina de Facebook vinculada
- aplicació a Meta for Developers
- permisos de Graph API
- token d'accés configurat a l'entorn

El sistema permet:

- sincronitzar posts d'Instagram cap a la base de dades
- mostrar-los al feed públic
- assignar categories als posts
- excloure posts perquè no tornin a aparèixer
- vincular notícies web amb posts d'Instagram
- registrar visites dels posts importats

També s'han documentat limitacions reals de Meta API:

- l'esborrat de posts via API no sempre està permès
- l'edició de caption pot fallar per permisos de l'aplicació

Quan una acció no es pot fer automàticament per limitació de Meta, el portal
mostra informació i enllaços perquè l'administrador pugui completar-la
manualment.

---

## 11. Newsletter i correu

El projecte utilitza Flask-Mail per enviar correus. La configuració es fa amb
variables d'entorn:

- `MAIL_SERVER`
- `MAIL_PORT`
- `MAIL_USE_TLS`
- `MAIL_USERNAME`
- `MAIL_PASSWORD`
- `MAIL_DEFAULT_SENDER`
- `CONTACT_RECIPIENT`

Funcionalitats relacionades:

- subscripció al newsletter
- baixa per token
- emails de contacte
- email de benvinguda o confirmació
- digest setmanal mitjançant CLI

La comanda és:

```bash
flask --app app weekly-digest
```

---

## 12. Seguretat

El projecte incorpora diverses mesures:

- Contrasenyes amb hash de Werkzeug.
- Protecció CSRF amb Flask-WTF.
- Rate limit al login amb Flask-Limiter.
- Cap accés directe a credencials dins del codi.
- Variables sensibles gestionades amb `.env`.
- Headers de seguretat:
  - `X-Content-Type-Options`
  - `X-Frame-Options`
  - `X-XSS-Protection`
  - `Referrer-Policy`
- Autoescape de Jinja2.
- Validacions de formularis i comprovació de duplicats.
- Validació i optimització d'imatges amb Pillow.

També s'han evitat consultes SQL manuals a les rutes. L'accés a dades passa per
SQLAlchemy i DAO, cosa que redueix el risc d'injecció SQL i centralitza la
lògica de persistència.

---

## 13. Optimitzacions del Sprint 8

El Sprint 8 s'ha centrat a millorar el rendiment sense canviar el comportament
visible de l'aplicació.

El detall tècnic complet de les optimitzacions, amb mètriques i canvis per
fitxer, es troba a `Documents/Sprint8_Optimitzacio.md`.

### 13.1 Eliminació de consultes N+1

Al feed de notícies, l'accés a categories podia generar una consulta addicional
per cada notícia. S'ha resolt amb `selectinload` a `NoticiaDAO`:

```python
Noticia.query.options(selectinload(Noticia.categories))
```

Això redueix moltes consultes petites a un nombre constant de consultes.

### 13.2 Índexs de base de dades

S'han afegit índexs a camps freqüents en `ORDER BY`, `WHERE` i relacions.
Aquesta millora és especialment important quan les taules creixin.

### 13.3 Compressió HTTP

S'ha afegit Flask-Compress amb suport per:

- Brotli
- gzip
- deflate

Això redueix els bytes transferits al navegador.

### 13.4 Cache-Control

Els fitxers estàtics tenen cache llarg:

```text
Cache-Control: public, max-age=2592000, immutable
```

Les pàgines HTML dinàmiques no es cachegen:

```text
Cache-Control: no-store, must-revalidate
```

### 13.5 Cache de categories

`CategoriaDAO.list_sorted()` guarda les categories ordenades en memòria i
invalida la cache quan es crea, actualitza o esborra una categoria.

### 13.6 Cache del feed unificat

La funció `_build_unified_feed()` té una cache en memòria amb TTL de 30 segons.
La cache s'invalida després de mutacions al panell d'administració.

### 13.7 ETag a `/api/feed`

L'endpoint JSON del feed genera un ETag. Si el client ja té la mateixa resposta,
pot rebre `304 Not Modified` en lloc de tornar a descarregar el payload.

### 13.8 Pool de connexions

S'ha configurat SQLAlchemy amb:

- `pool_pre_ping`
- `pool_recycle`
- `pool_size`
- `max_overflow`

Això millora l'estabilitat amb PostgreSQL quan hi ha connexions inactives.

### 13.9 Slow query logger

Les consultes lentes es registren als logs si superen el llindar definit per
`SLOW_QUERY_MS`.

### 13.10 Server-Timing

Cada resposta inclou un header `Server-Timing`, útil per veure el temps de
resposta al navegador.

### 13.11 SQLite WAL

En desenvolupament amb SQLite a fitxer, s'activa WAL per millorar la concurrència
de lectura.

### 13.12 CSS extern i preload de Quill

El CSS principal està separat en `static/css/main.css`, fet que permet cache del
navegador. Als formularis amb editor ric es fa preload de Quill.js.

---

## 14. Comandes CLI

El projecte inclou diverses comandes útils:

| Comanda | Funció |
|---|---|
| `flask --app app weekly-digest` | Envia resum setmanal als subscriptors |
| `flask --app app backup` | Genera un dump SQL a `backups/` |
| `flask --app app benchmark --iter 30` | Mesura temps de funcions crítiques |
| `flask --app app seed-demo` | Genera dades falses per demo o captures |

També hi ha scripts auxiliars:

- `scripts/init_db.py`
- `scripts/create_superadmin.py`
- `get_permanent_token.py`

---

## 15. Posada en marxa

### 15.1 Mode Docker

```bash
cp .env.example .env
docker compose up -d --build
```

L'aplicació queda disponible a:

```text
http://localhost:5000
```

PostgreSQL queda exposat a:

```text
localhost:5433
```

Per aturar:

```bash
docker compose down
```

Per esborrar també els volums:

```bash
docker compose down -v
```

### 15.2 Mode local

```bash
source .venv/bin/activate
cp .env.example .env
python scripts/create_superadmin.py
python app.py
```

En local, si no es defineix `DATABASE_URL`, es pot treballar amb SQLite.

---

## 16. Proves i verificació

El projecte disposa d'una suite de tests automatitzats amb pytest.

Comanda executada:

```bash
.venv/bin/python -m pytest -q
```

Resultat verificat:

```text
67 passed in 9.10s
```

Els tests cobreixen:

- rutes públiques
- login i dashboard admin
- creació de notícies
- categories
- AJAX de categories
- models SQLAlchemy
- contacte i emails
- newsletter
- integració de categories amb Instagram
- edició de posts d'Instagram
- exports CSV
- robots.txt i sitemap.xml
- healthcheck
- optimització d'imatges
- registre de visites

El fet que els 67 tests passin després de les optimitzacions confirma que les
millores de rendiment no han trencat el comportament existent.

---

## 17. Documentació existent

A més d'aquesta memòria final, el projecte conserva documentació específica:

| Document | Contingut |
|---|---|
| `Documents/Memoria_Final_Projecte.md` | Memòria final Sprint 8 (aquest document) |
| `Documents/Document_Implementació.md` | Requisits i plantejament inicial |
| `Documents/SPRINT6_Configuracio_Instagram_API.md` | Configuració completa de Meta / Instagram |
| `Documents/Sprint7_MVC_DAO.md` | Refactor MVC + DAO amb captures |
| `Documents/Sprint8_Optimitzacio.md` | Optimitzacions de rendiment |
| `Documents/schema.sql` | Esquema SQL |
| `Documents/ModelERD/BD.png` | Diagrama de base de dades |

També hi ha PDFs amb captures del portal en mode clar i fosc, tant de la part
pública com de la part d'administració.

---

## 18. Limitacions conegudes

Les principals limitacions actuals són:

- Algunes accions sobre Instagram depenen dels permisos de Meta API i poden no
  funcionar automàticament.
- El feed unificat encara combina i ordena dades en Python. Amb el volum actual
  és ràpid, però amb moltes dades es podria migrar a una paginació SQL més
  estricta.
- Les imatges pujades s'optimitzen, però no s'ha migrat tot el sistema a WebP
  per evitar trencar URLs existents.
- No hi ha GitHub Actions configurat per executar tests automàticament a cada
  push o pull request.
- No hi ha informe de cobertura amb `pytest-cov`.
- La capa DAO no usa interfícies `abc`; està acoblada a SQLAlchemy (vegeu apartat
  6.5). És una limitació acceptada en una BD única, no un defecte funcional.

Aquestes limitacions no impedeixen el funcionament del projecte, però són bons
candidats per a evolucions futures.

---

## 19. Millores futures

Algunes millores que es podrien aplicar més endavant:

- Afegir CI amb GitHub Actions.
- Afegir cobertura de tests amb `pytest-cov`.
- Convertir imatges pujades a WebP mantenint compatibilitat amb registres
  antics.
- Fer paginació SQL real del feed unificat.
- Afegir més tests end-to-end amb navegador.
- Millorar el sistema de rols si hi hagués més perfils d'usuari.
- Afegir panell de configuració per valors que ara es gestionen amb variables
  d'entorn.
- Introduir interfícies `abc` per DAO si es recuperen diversos backends (com a la
  branca històrica `main`).

---

## 20. Conclusions

El projecte final és una aplicació Flask completa, amb una arquitectura clara i
funcionalitats suficients per cobrir les necessitats plantejades: portal públic,
administració privada, gestió de notícies, socis, donacions, newsletter,
Instagram, estadístiques i desplegament amb Docker.

La branca `unify-db` deixa el projecte en un estat coherent: una sola capa de
persistència relacional amb SQLAlchemy, compatible amb SQLite en entorns locals
i PostgreSQL en Docker. La capa DAO separa l'accés a dades dels controladors
(classes concretes amb `BaseDAO`, no interfícies `abc`) i facilita manteniment
i proves; la justificació d'aquest disseny es detalla a l'apartat 6.5.

El Sprint 8 ha servit per millorar rendiment i preparar aquesta documentació
final. Les optimitzacions aplicades són conservadores i mesurables: menys
consultes, compressió HTTP, cache, ETag, headers de timing, índexs i eines de
benchmark.

Finalment, la suite de proves automatitzades passa correctament amb 67 tests,
cosa que dona confiança que el projecte es manté estable després dels canvis.
