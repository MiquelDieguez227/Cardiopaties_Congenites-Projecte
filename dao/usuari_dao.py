from typing import List, Optional
from models.sql_models import Usuari
from .base import BaseDAO


class UsuariDAO(BaseDAO[Usuari]):
    def __init__(self):
        super().__init__(Usuari)

    def by_username(self, username: str) -> Optional[Usuari]:
        return Usuari.query.filter_by(username=username).first()

    def by_email(self, email: str) -> Optional[Usuari]:
        return Usuari.query.filter_by(email=email).first()

    def list_ordered(self) -> List[Usuari]:
        return Usuari.query.order_by(Usuari.id).all()
