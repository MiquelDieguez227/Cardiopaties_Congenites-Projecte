from typing import List, Optional
from datetime import datetime, timedelta
from database.sql import db
from models.sql_models import VisitaLog, VisitaNoticia, VisitaInstagram
from .base import BaseDAO


class VisitaLogDAO(BaseDAO[VisitaLog]):
    def __init__(self):
        super().__init__(VisitaLog)

    def log(self, target_type: str, target_id: str, commit: bool = False) -> VisitaLog:
        entry = VisitaLog(target_type=target_type, target_id=str(target_id))
        db.session.add(entry)
        if commit:
            db.session.commit()
        return entry

    def since(self, dt: datetime) -> List[VisitaLog]:
        return VisitaLog.query.filter(VisitaLog.ts >= dt).all()


class VisitaNoticiaDAO(BaseDAO[VisitaNoticia]):
    def __init__(self):
        super().__init__(VisitaNoticia)

    def increment(self, noticia_id: int, commit: bool = True) -> VisitaNoticia:
        v = db.session.get(VisitaNoticia, noticia_id)
        if v:
            v.comptador += 1
        else:
            v = VisitaNoticia(noticia_id=noticia_id, comptador=1)
            db.session.add(v)
        if commit:
            db.session.commit()
        return v


class VisitaInstagramDAO(BaseDAO[VisitaInstagram]):
    def __init__(self):
        super().__init__(VisitaInstagram)

    def increment(self, ig_id: str, commit: bool = True) -> VisitaInstagram:
        v = db.session.get(VisitaInstagram, ig_id)
        if v:
            v.comptador += 1
        else:
            v = VisitaInstagram(ig_id=ig_id, comptador=1)
            db.session.add(v)
        if commit:
            db.session.commit()
        return v
