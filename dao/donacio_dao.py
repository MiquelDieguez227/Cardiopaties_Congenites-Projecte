from typing import List
from models.sql_models import Donacio
from .base import BaseDAO


class DonacioDAO(BaseDAO[Donacio]):
    def __init__(self):
        super().__init__(Donacio)

    def list_recent(self) -> List[Donacio]:
        return Donacio.query.order_by(Donacio.data.desc()).all()
