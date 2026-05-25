from typing import List, Optional
from sqlalchemy.orm import joinedload, selectinload
from database.sql import db
from models.sql_models import Noticia, Categoria
from .base import BaseDAO


class NoticiaDAO(BaseDAO[Noticia]):
    def __init__(self):
        super().__init__(Noticia)

    def list_recent(self, limit: Optional[int] = None, offset: int = 0) -> List[Noticia]:
        q = (Noticia.query
             .options(selectinload(Noticia.categories))
             .order_by(Noticia.data_publicacio.desc()))
        if offset:
            q = q.offset(offset)
        if limit:
            q = q.limit(limit)
        return q.all()

    def count_all(self) -> int:
        return Noticia.query.count()

    def list_with_relations(self) -> List[Noticia]:
        return Noticia.query.options(
            joinedload(Noticia.categories),
            joinedload(Noticia.autor),
        ).all()

    def list_by_categoria_nom(self, cat_nom: str, limit: Optional[int] = None,
                              offset: int = 0) -> List[Noticia]:
        q = (Noticia.query
             .options(selectinload(Noticia.categories))
             .join(Noticia.categories)
             .filter(Categoria.nom == cat_nom)
             .order_by(Noticia.data_publicacio.desc()))
        if offset:
            q = q.offset(offset)
        if limit:
            q = q.limit(limit)
        return q.all()

    def count_by_categoria_nom(self, cat_nom: str) -> int:
        return (Noticia.query
                .join(Noticia.categories)
                .filter(Categoria.nom == cat_nom)
                .count())

    def set_categories(self, noticia: Noticia, cat_ids: List[int], commit: bool = False) -> None:
        if cat_ids:
            noticia.categories = Categoria.query.filter(Categoria.id.in_(cat_ids)).all()
        else:
            noticia.categories = []
        if commit:
            db.session.commit()
