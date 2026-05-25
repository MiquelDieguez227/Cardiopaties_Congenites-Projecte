# Document de Requisits del Projecte
## Projecte: AMCTE - Portal de l'Associació Mima el Cor

### 1. Descripció del Projecte
La idea és fer una pàgina web per a l'associació AMCTE (Mima el Cor - Terres de l'Ebre). El portal serveix per informar sobre les activitats de l'associació i donar suport a les famílies.
Volem que la web estigui molt connectada amb Instagram, perquè és on hi ha més moviment avui en dia.

Pel que fa al disseny, els **colors corporatius** que utilitzarem són:
*   **Blanc**
*   **Roig**
*   **Negre**

### 2. Què ha de fer la web? (Requisits Funcionals)

#### 2.1 Zona d'Administració (Privada)
*   **Accés Ocult**: No hi haurà un botó de "Login" a la portada. L'administrador entrarà per una adreça especial que només sabrà ell.
*   **Gestió**: Des d'allí es podran escriure les notícies, esborrar-les o editar-les, i també veure qui ha fet donacions.

#### 2.2 Socis i Donacions
Hem agafat d'exemple la web de la *Fundación del Corazón*.
*   **Fer-se Soci**: Un formulari complet on et demana les dades personals i bancàries per cobrar la quota.
*   **Donacions Puntuals**: Un formulari més senzill per si algú vol donar diners una sola vegada (per PayPal, Bizum, Targeta...).
*   **Pagaments**: El sistema haurà de guardar una referència de que s'ha fet el pagament.

#### 2.3 El Blog ("Mimarelcor")
*   **Notícies**: Poder crear notícies amb títol, text i foto de portada.
*   **Categories**: Poder etiquetar les notícies (ex: "Investigació", "Activitats").
*   **Fotos**: Que es puguin pujar imatges.

#### 2.4 Instagram
*   **Veure posts**: A la pàgina principal sortiran automàticament les últimes fotos que s'hagin penjat a l'Instagram de l'associació.
*   **Publicar (Opcional)**: Si es pot, estaria bé que quan publiques una notícia a la web també es pugui enviar a Instagram.

#### 2.5 Correu (Futur)
*   Més endavant, volem mirar si es pot fer que quan arribi un correu d'una altra associació, el sistema avisi o creï un esborrany de notícia sol.

#### 2.6 Part Pública
*   **Cercador**: Per buscar notícies.
*   **Contacte**: Un formulari perquè la gent pugui enviar missatges.

### 3. Com ha de ser? (Requisits No Funcionals)

*   **Web Adaptable (Mobile)**: La web s'ha de veure bé tant en ordinador com en mòbil (disseny responsive), ja que molta gent entrarà pel telèfon.
*   **Accessibilitat**: Els colors i lletres han de ser clars i fàcils de llegir.
*   **Ràpida**: Que les fotos no tardin molt a carregar-se.
*   **Segura**: Farem servir les proteccions que ja porta Flask i SQLAlchemy per evitar atacs a la base de dades.

### 4. Tecnologies que utilitzarem
*   **Backend**: Python amb Flask.
*   **Base de Dades**: Oracle XE (connectat amb SQLAlchemy).
*   **Frontend**: HTML, CSS i una mica de JavaScript.
*   **Connexions externes**: Instagram Graph API.
