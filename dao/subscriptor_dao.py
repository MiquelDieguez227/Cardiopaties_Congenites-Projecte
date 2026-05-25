from typing import List, Optional
import uuid
from database.sql import db
from models.sql_models import Subscripcio
from .base import BaseDAO


class SubscriptorDAO(BaseDAO[Subscripcio]):
    def __init__(self):
        super().__init__(Subscripcio)

    def by_email(self, email: str) -> Optional[Subscripcio]:
        return Subscripcio.query.filter_by(email=email).first()

    def list_all(self, order_by=None) -> List[Subscripcio]:
        return Subscripcio.query.all()

    def create_with_token(self, email: str) -> Subscripcio:
        sub = Subscripcio(token=str(uuid.uuid4()), email=email)
        db.session.add(sub)
        db.session.commit()
        return sub
