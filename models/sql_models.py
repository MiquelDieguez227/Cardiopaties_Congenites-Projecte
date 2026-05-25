from database.sql import db
from datetime import datetime, timezone


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


noticia_categoria = db.Table(
    'noticia_categoria',
    db.Column('noticia_id', db.Integer, db.ForeignKey('noticia.id'), primary_key=True),
    db.Column('categoria_id', db.Integer, db.ForeignKey('categoria.id'), primary_key=True)
)


instagram_categoria = db.Table(
    'instagram_categoria',
    db.Column('ig_id', db.String(100), db.ForeignKey('instagram_post.ig_id', ondelete='CASCADE'), primary_key=True),
    db.Column('categoria_id', db.Integer, db.ForeignKey('categoria.id'), primary_key=True)
)


class Usuari(db.Model):
    __tablename__ = 'usuari'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='admin')

    noticies = db.relationship('Noticia', back_populates='autor', lazy=True)

    def __repr__(self):
        return f'<Usuari {self.username}>'


class Categoria(db.Model):
    __tablename__ = 'categoria'

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50), nullable=False, unique=True, index=True)

    noticies = db.relationship('Noticia', secondary=noticia_categoria, back_populates='categories', lazy=True)
    instagram_posts = db.relationship('InstagramPost', secondary=instagram_categoria, back_populates='categories', lazy=True)

    def __repr__(self):
        return f'<Categoria {self.nom}>'


class Noticia(db.Model):
    __tablename__ = 'noticia'

    id = db.Column(db.Integer, primary_key=True)
    titol = db.Column(db.String(200), nullable=False)
    contingut = db.Column(db.Text, nullable=False)
    imatge_url = db.Column(db.String(255))
    enllac_extern = db.Column(db.String(255))
    text_align = db.Column(db.String(10), nullable=False, server_default='left')
    data_publicacio = db.Column(db.DateTime, nullable=False, default=_utcnow, index=True)
    origen = db.Column(db.String(20), nullable=False, default='web', index=True)
    instagram_id = db.Column(db.String(100), index=True)

    usuari_id = db.Column(db.Integer, db.ForeignKey('usuari.id'), nullable=False)
    autor = db.relationship('Usuari', back_populates='noticies')
    categories = db.relationship('Categoria', secondary=noticia_categoria, back_populates='noticies', lazy=True)
    visites = db.relationship('VisitaNoticia', back_populates='noticia', uselist=False, cascade='all, delete-orphan')
    instagram_link = db.relationship('NoticiaInstagramLink', back_populates='noticia', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Noticia {self.titol}>'


class Soci(db.Model):
    __tablename__ = 'soci'

    id = db.Column(db.Integer, primary_key=True)
    nif = db.Column(db.String(20), nullable=False, unique=True)
    nom = db.Column(db.String(50), nullable=False)
    primer_cognom = db.Column(db.String(50), nullable=False)
    segon_cognom = db.Column(db.String(50), nullable=False)
    cognoms = db.Column(db.String(100))
    email = db.Column(db.String(100), nullable=False)
    telefon = db.Column(db.String(20))
    data_naixement = db.Column(db.Date)
    professio = db.Column(db.String(100))
    adreca = db.Column(db.String(255))
    adreca2 = db.Column(db.String(255))
    codi_postal = db.Column(db.String(10))
    municipi = db.Column(db.String(100))
    ciutat = db.Column(db.String(50))
    provincia = db.Column(db.String(50))
    pais = db.Column(db.String(50))
    quota_anual = db.Column(db.Numeric(10, 2), nullable=False, default=30.00)
    tipus_pagament = db.Column(db.String(20), nullable=False)
    iban = db.Column(db.String(50))
    data_alta = db.Column(db.Date, nullable=False, index=True)
    data_baixa = db.Column(db.Date, index=True)
    token_baixa = db.Column(db.String(36), unique=True)

    donacions = db.relationship('Donacio', back_populates='soci', lazy=True)

    def __repr__(self):
        return f'<Soci {self.nom} {self.primer_cognom}>'


class Donacio(db.Model):
    __tablename__ = 'donacio'

    id = db.Column(db.Integer, primary_key=True)
    import_ = db.Column('import', db.Numeric(10, 2), nullable=False)
    data = db.Column(db.Date, nullable=False, index=True)
    metode_pagament = db.Column(db.String(20), nullable=False)
    nom_donant = db.Column(db.String(100))
    email_donant = db.Column(db.String(100))

    soci_id = db.Column(db.Integer, db.ForeignKey('soci.id'))
    soci = db.relationship('Soci', back_populates='donacions')

    def __repr__(self):
        return f'<Donacio {self.import_} de {self.nom_donant}>'


class Subscripcio(db.Model):
    __tablename__ = 'subscripcio'

    token = db.Column(db.String(36), primary_key=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    data = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def __repr__(self):
        return f'<Subscripcio {self.email}>'


class VisitaLog(db.Model):
    __tablename__ = 'visita_log'

    id = db.Column(db.Integer, primary_key=True)
    target_type = db.Column(db.String(20), nullable=False)  # 'noticia' o 'instagram'
    target_id = db.Column(db.String(100), nullable=False)
    ts = db.Column(db.DateTime, nullable=False, default=_utcnow, index=True)

    __table_args__ = (
        db.Index('ix_visita_log_target', 'target_type', 'target_id'),
    )


class VisitaNoticia(db.Model):
    __tablename__ = 'visita_noticia'

    noticia_id = db.Column(db.Integer, db.ForeignKey('noticia.id'), primary_key=True)
    comptador = db.Column(db.Integer, nullable=False, default=0)

    noticia = db.relationship('Noticia', back_populates='visites')

    def __repr__(self):
        return f'<VisitaNoticia noticia={self.noticia_id} visites={self.comptador}>'


class InstagramPost(db.Model):
    __tablename__ = 'instagram_post'

    ig_id = db.Column(db.String(100), primary_key=True)
    caption = db.Column(db.Text)
    media_url = db.Column(db.String(500))
    permalink = db.Column(db.String(500))
    timestamp = db.Column(db.String(30), index=True)
    media_type = db.Column(db.String(20))
    titol = db.Column(db.String(200))

    categories = db.relationship('Categoria', secondary=instagram_categoria, back_populates='instagram_posts', lazy=True)

    def __repr__(self):
        return f'<InstagramPost {self.ig_id}>'


class InstagramExcluded(db.Model):
    __tablename__ = 'instagram_excluded'
    ig_id = db.Column(db.String(100), primary_key=True)


class VisitaInstagram(db.Model):
    __tablename__ = 'visita_instagram'

    ig_id = db.Column(db.String(100), primary_key=True)
    comptador = db.Column(db.Integer, nullable=False, default=0)

    def __repr__(self):
        return f'<VisitaInstagram ig={self.ig_id} visites={self.comptador}>'


class NoticiaInstagramLink(db.Model):
    __tablename__ = 'noticia_instagram_link'

    noticia_id = db.Column(db.Integer, db.ForeignKey('noticia.id'), primary_key=True)
    ig_media_id = db.Column(db.String(100), nullable=False)
    permalink = db.Column(db.String(500))

    noticia = db.relationship('Noticia', back_populates='instagram_link')

    def __repr__(self):
        return f'<NoticiaInstagramLink noticia={self.noticia_id} ig={self.ig_media_id}>'
