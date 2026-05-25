"""Capa DAO (Data Access Object) — patró MVC + DAO Sprint 7.

Tots els accessos a BD passen per aquí. Controllers (routes) consumeixen
instàncies singleton i mai criden `Model.query` ni `db.session` directament.
"""
from .base import BaseDAO
from .noticia_dao import NoticiaDAO
from .usuari_dao import UsuariDAO
from .soci_dao import SociDAO
from .donacio_dao import DonacioDAO
from .subscriptor_dao import SubscriptorDAO
from .categoria_dao import CategoriaDAO
from .instagram_dao import InstagramPostDAO, InstagramExcludedDAO, NoticiaInstagramLinkDAO
from .visita_dao import VisitaLogDAO, VisitaNoticiaDAO, VisitaInstagramDAO

# Singletons reutilitzables
noticia_dao = NoticiaDAO()
usuari_dao = UsuariDAO()
soci_dao = SociDAO()
donacio_dao = DonacioDAO()
subscriptor_dao = SubscriptorDAO()
categoria_dao = CategoriaDAO()
instagram_post_dao = InstagramPostDAO()
instagram_excluded_dao = InstagramExcludedDAO()
noticia_ig_link_dao = NoticiaInstagramLinkDAO()
visita_log_dao = VisitaLogDAO()
visita_noticia_dao = VisitaNoticiaDAO()
visita_instagram_dao = VisitaInstagramDAO()

__all__ = [
    'BaseDAO',
    'NoticiaDAO', 'UsuariDAO', 'SociDAO', 'DonacioDAO', 'SubscriptorDAO',
    'CategoriaDAO', 'InstagramPostDAO', 'InstagramExcludedDAO', 'NoticiaInstagramLinkDAO',
    'VisitaLogDAO', 'VisitaNoticiaDAO', 'VisitaInstagramDAO',
    'noticia_dao', 'usuari_dao', 'soci_dao', 'donacio_dao', 'subscriptor_dao',
    'categoria_dao', 'instagram_post_dao', 'instagram_excluded_dao', 'noticia_ig_link_dao',
    'visita_log_dao', 'visita_noticia_dao', 'visita_instagram_dao',
]
