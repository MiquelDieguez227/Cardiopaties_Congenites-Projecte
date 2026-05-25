"""Capa DAO base — patró Data Access Object.

Aïlla l'accés a dades dels controladors (routes). Tota query SQLAlchemy passa
per aquí; routes mai criden `db.session` ni `Model.query` directament.

Beneficis:
- Reutilització (mateixa query des de routes, CLI, tests)
- Testabilitat (mock DAO sense aixecar BD)
- Punt únic per afegir auth checks, logging, validació
- Independència de l'ORM (canviar SQLAlchemy per altra eina = tocar només DAO)
"""
from __future__ import annotations
from typing import Generic, TypeVar, Type, Optional, List, Any
from database.sql import db

T = TypeVar('T', bound=db.Model)

class BaseDAO(Generic[T]):
    """CRUD genèric sobre un model SQLAlchemy."""

    model: Type[T]

    def __init__(self, model: Type[T]):
        self.model = model

    # ─── Lectura ───────────────────────────────────────────────
    def get(self, pk: Any) -> Optional[T]:
        return db.session.get(self.model, pk)

    def get_or_404(self, pk: Any) -> T:
        obj = self.get(pk)
        if obj is None:
            from flask import abort
            abort(404)
        return obj

    def list_all(self, order_by=None) -> List[T]:
        q = self.model.query
        if order_by is not None:
            q = q.order_by(order_by)
        return q.all()

    def filter_by(self, **kwargs) -> List[T]:
        return self.model.query.filter_by(**kwargs).all()

    def first_by(self, **kwargs) -> Optional[T]:
        return self.model.query.filter_by(**kwargs).first()

    def count(self) -> int:
        return self.model.query.count()

    def exists(self, **kwargs) -> bool:
        return db.session.query(
            self.model.query.filter_by(**kwargs).exists()
        ).scalar()

    # ─── Escriptura ────────────────────────────────────────────
    def add(self, obj: T, commit: bool = True) -> T:
        db.session.add(obj)
        if commit:
            db.session.commit()
        return obj

    def create(self, commit: bool = True, **fields) -> T:
        obj = self.model(**fields)
        return self.add(obj, commit=commit)

    def update(self, obj: T, commit: bool = True, **fields) -> T:
        for k, v in fields.items():
            setattr(obj, k, v)
        if commit:
            db.session.commit()
        return obj

    def delete(self, obj: T, commit: bool = True) -> None:
        db.session.delete(obj)
        if commit:
            db.session.commit()

    def commit(self) -> None:
        db.session.commit()

    def rollback(self) -> None:
        db.session.rollback()
