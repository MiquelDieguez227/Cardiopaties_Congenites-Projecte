from typing import List, Optional
from collections import namedtuple
from database.sql import db
from models.sql_models import Categoria
from .base import BaseDAO

CategoriaLite = namedtuple('CategoriaLite', ['id', 'nom'])


class CategoriaDAO(BaseDAO[Categoria]):
    def __init__(self):
        super().__init__(Categoria)
        self._cache_sorted: Optional[List[CategoriaLite]] = None

    def list_sorted(self) -> List[CategoriaLite]:
        if self._cache_sorted is None:
            self._refresh_cache()
        return self._cache_sorted

    def _refresh_cache(self) -> None:
        rows = (db.session.query(Categoria.id, Categoria.nom)
                .order_by(Categoria.nom.asc()).all())
        self._cache_sorted = [CategoriaLite(r.id, r.nom) for r in rows]

    def invalidate_cache(self) -> None:
        self._cache_sorted = None

    def create(self, **kwargs):
        obj = super().create(**kwargs)
        self.invalidate_cache()
        return obj

    def update(self, obj, **kwargs):
        r = super().update(obj, **kwargs)
        self.invalidate_cache()
        return r

    def delete(self, obj, commit: bool = True):
        super().delete(obj, commit=commit)
        self.invalidate_cache()

    def find_case_insensitive(self, nom: str) -> Optional[Categoria]:
        return Categoria.query.filter(db.func.lower(Categoria.nom) == nom.lower()).first()

    def by_ids(self, ids: List[int]) -> List[Categoria]:
        if not ids:
            return []
        return Categoria.query.filter(Categoria.id.in_(ids)).all()
