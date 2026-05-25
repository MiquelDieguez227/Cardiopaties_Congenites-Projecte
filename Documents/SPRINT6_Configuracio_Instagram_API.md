# Configuració de la Instagram Graph API per al Portal AMCTE

**Mòdul:** MP0486 — Projecte  
**Alumne:** Miquel Diéguez

---

## Introducció

Per integrar l'Instagram de l'associació AMCTE al portal web, cal configurar diverses coses a les plataformes de Meta. Aquest document descriu **pas a pas** tot el procés: des de convertir el compte d'Instagram a compte professional fins a obtenir un token d'accés permanent per a l'API.

La integració requereix:
1. Un compte d'Instagram de tipus **Professional (Business)**
2. Una **pàgina de Facebook** vinculada al compte d'Instagram
3. Una **aplicació a Meta for Developers** per accedir a l'API
4. Un **token d'accés permanent** per autenticar les peticions

---

## Pas 1 — Convertir el compte d'Instagram a compte Professional

L'Instagram Graph API **no funciona amb comptes personals**. Únicament es pot accedir via API a comptes de tipus **Business** o **Creator**.

**Procediment:**
1. Obrir la app d'Instagram → **Configuració** → **Compte**.
![Captura del compte professional d'Instagram](img_sprint6/1.png)


2. Seleccionar **"Canviar a compte professional"**. A la captura es veu "Cambiar a creador" perque ja tinc la cuenta a Empresarial.

3. Triar la categoria de l'associació (ex: *Organització sense ànim de lucre*).

4. Seleccionar el tipus **"Empresarial"**.
![Canviar a compte professional](img_sprint6/2.png)








---

## Pas 2 — Crear una pàgina de Facebook per a l'associació

L'Instagram Graph API funciona a través de les **pàgines de Facebook**. Un compte d'Instagram Business ha d'estar vinculat a una pàgina de Facebook per poder generar el token d'accés de l'API.

**Procediment:**
1. Accedir a [facebook.com](https://facebook.com) → **"Menú"** → **"Paginas"**.
![Menu](img_sprint6/3.png)

2. Omplir les dades:
  

    ![Crear pagina](img_sprint6/4.png)

    ![Crear pagina](img_sprint6/5.png)
    - Nom: *AMCTE - Associació Mima el Cor*
    - Categoria: *Organització sense ànim de lucre / Salut*

    ![Crear pagina](img_sprint6/6.png)

3. Afegir foto de perfil i portada.


4. Publicar la pàgina. I ja ens sortiria la nostra pagina creada.

  ![Crear pagina](img_sprint6/7.png)

---

## Pas 3 — Vincular el compte d'Instagram a la pàgina de Facebook

**Procediment (des de la pàgina de Facebook):**
1. Anar a la pàgina de Facebook que acabem de crear i fer clic a **Cambiar**→ **Configuració** → **Comptes vinculats** → **Instagram**.

   ![Linkear cuenta de Instagram](img_sprint6/8.png)

   ![Linkear cuenta de Instagram](img_sprint6/9.png)

   ![Linkear cuenta de Instagram](img_sprint6/10.png)

   ![Linkear cuenta de Instagram](img_sprint6/11.png)
   
2. Fer clic a **"Connectar compte"** i introduir les credencials d'Instagram.
3. Acceptar la vinculació.

---

## Pas 4 — Crear una aplicació a Meta for Developers

Per fer peticions a l'Instagram Graph API cal una **App de Meta** que proporcioni l'`App ID` i l'`App Secret` necessaris per generar tokens d'accés.

**Procediment:**
1. Accedir a [developers.facebook.com](https://developers.facebook.com) i iniciar sessió.
2. Fer clic a **"Mis aplicaciones"** → **"Crear aplicacion"**.

   ![App](img_sprint6/12.png)

   ![App](img_sprint6/13.png)

3. Seleccionar el tipus: **"Business"**.

   

4. A la pantalla de **"Casos de uso"**, filtrar per **"Administración de contenido"** i seleccionar:
   > **"Administrar mensajes y contenido de Instagram"**  
   > *(Permet llegir, crear i gestionar publicacions de comptes d'Instagram Business via l'Instagram Graph API)*

   ![App](img_sprint6/14.png)

5. A la pantalla **"Empresa"**, seleccionar el portfolio empresarial de l'associació:
   > **mimarelcor_te**  
   > *(Aquesta és la pàgina de Meta Business Suite creada anteriorment, que vincula la pàgina de Facebook amb el compte d'Instagram)*

   ![App](img_sprint6/15.png)
   

6. Omplir les dades:
   - Nom: *AMCTE Portal*
   - Email de contacte del desenvolupador.

   

7. Fer clic a **"Crear app"**.

   ![App](img_sprint6/16.png)

---

## Pas 5 — Accedir "Instagram Graph API"

1. Entrem a la app que acabem de crear.

   ![App](img_sprint6/17.png)

2. Buscar **"Herramientas"** i fer clic a **"Explorador de la API Graph"**.

   ![App](img_sprint6/18.png)

---

## Pas 6 — Configurar els permisos de l'aplicació

A **"Permisos i funcions"** de l'app, verificar que els permisos necessaris estan disponibles:

| Permís | Funció |
|--------|--------|
| `instagram_basic` | Llegir posts i perfil |
| `instagram_content_publish` | Publicar nou contingut a Instagram |
| `pages_show_list` | Accedir a les pàgines de Facebook vinculades |
| `pages_read_engagement` | Llegir contingut de les pàgines |
| `business_management` | Accés a Meta Business Suite |

   ![App](img_sprint6/19.png)
---

## Pas 7 — Obtenir el token d'accés via Graph API Explorer

El [Graph API Explorer](https://developers.facebook.com/tools/explorer) permet generar tokens d'accés manualment. El token generat aquí és **temporal** (expira en 1-2 hores); al Pas 8 es converteix en permanent.

**Procediment:**
1. Accedir al Graph API Explorer.
2. Seleccionar l'app creada al menú desplegable superior dret.
3. Fer clic a **"Generar token d'accés"**.
4. Marcar els permisos necessaris (els del Pas 6).
5. Acceptar les sol·licituds de permisos.
6. Copiar el **token temporal** generat (és una cadena de text molt llarga)i la pegarem al pass seguent a l'script **get_permanent_token.py**.

   ![App](img_sprint6/20.png)

   ![App](img_sprint6/21.png)


---

## Pas 8 — Convertir el token temporal en token permanent

El token generat al Pas 7 expira en **1-2 hores**. Per evitar haver-lo de renovar cada vegada, s'utilitza un script Python que el converteix en un **Page Access Token** que **no expira mai**.

### On es troba l'script?

L'script es troba a l'arrel del projecte:
```
Cardiopaties_Congenites/get_permanent_token.py
```

### Quines dades necessita?

L'script necessita tres dades clau que posaràs directament a dins del fitxer:

| Dada | On es troba |
|----------|-------------|
| `APP_ID` | Al tauler de l'app a Meta for Developers → "Información básica" → **Identificador de l'app** |
| `APP_SECRET` | Al tauler de l'app a Meta for Developers → "Información básica" → **Clau secreta de l'app** (fer clic a "Mostrar") |
| `TOKEN TEMPORAL` | És el token generat al Graph API Explorer (Pas 7) |
   1. Tornem a **Mis Aplicaciones** i seleccionem la nostra app. 
   
   ![App](img_sprint6/22.png)

   2. Anem a **Infomracion basica** per obtenir el nostre **APP_ID** i **APP_SECRET**.

   ![App](img_sprint6/23.png)


   3. Copiem el **APP_ID** i **APP_SECRET**, per ficar-ho al nostre script **get_permanent_token.py**.

   ![App](img_sprint6/24.png)
   

### Com s'executa?

1. Obrir el fitxer `get_permanent_token.py`.
2. Omplir els tres valors de la secció de configuració:
   ```python
   APP_ID = 'el_teu_app_id'   # ← enganxa aquí la teva APP_ID
   APP_SECRET = 'el_teu_app_secret'   # ← enganxa aquí la teva APP_SECRET
   TEMP_TOKEN = 'EAAMZCYZAgxd48...'   # ← enganxa aquí el token llarg del Graph API Explorer
   ```
3. Executar l'script des del terminal:
   ```bash
   python get_permanent_token.py
   ```
4. La consola mostrarà dos passos:
   - **PAS A:** Intercanvia el token temporal per un de 60 dies
   - **PAS B:** Genera el Page Access Token definitiu (no expira mai)

   Exemple de sortida:
   ```
   --- PAS A: Intercanviant per Long-Lived User Token (60 dies) ---
   ✓ Long-Lived User Token obtingut! Expira en: 60 dies

   --- PAS B: Obtenint Page Access Token (NO expira mai) ---
   Pagina: AMCTE - Associació Mima el Cor
   PAGE ACCESS TOKEN (permanent):
   EAAMZCYZAgxd48BRB637FZA41jtSgEE...
   ```

5. Copiar el **PAGE ACCESS TOKEN** que apareix i enganxar-lo al fitxer `.env` del projecte:
   ```
   META_APP_TOKEN=EAAMZCYZAgxd48BRB637...
   ```

   ![App](img_sprint6/25.png)


### Per què funciona sense expirar?

El **Page Access Token** està associat a la **pàgina de Facebook** (no a l'usuari), per la qual cosa no té data de caducitat. Mentre l'app de Meta existeixi i la pàgina estigui activa, el token continuarà funcionant indefinidament.

---

## Pas 9 — Verificar la integració al portal

1. Iniciar el servidor Flask: `python app.py`
2. Accedir al **Panell Admin** → fer clic a **"↻ Sincronitzar Instagram"**.
3. Si tot és correcte, apareixerà un missatge confirmant les publicacions sincronitzades(Sempre que ja tinguesem algo penjat al Instagram).

---