from typing import List, Optional
from datetime import date
from database.sql import db
from models.sql_models import Soci
from .base import BaseDAO


class SociDAO(BaseDAO[Soci]):
    def __init__(self):
        super().__init__(Soci)

    def by_nif(self, nif: str) -> Optional[Soci]:
        return Soci.query.filter_by(nif=nif).first()

    def by_email(self, email: str) -> Optional[Soci]:
        return Soci.query.filter_by(email=email).first()

    def by_nif_email(self, nif: str, email: str) -> Optional[Soci]:
        return Soci.query.filter_by(nif=nif, email=email).first()

    def by_token_baixa(self, token: str) -> Optional[Soci]:
        return Soci.query.filter_by(token_baixa=token).first()

    def list_recent_alta(self) -> List[Soci]:
        return Soci.query.order_by(Soci.data_alta.desc()).all()

    def mark_baixa(self, soci: Soci, when: Optional[date] = None) -> Soci:
        soci.data_baixa = when or date.today()
        db.session.commit()
        return soci

    def mark_alta(self, soci: Soci) -> Soci:
        soci.data_baixa = None
        db.session.commit()
        return soci
