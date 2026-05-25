"""DAOs sobre les entitats Instagram (BD local — l'accés a Meta API resta a services/instagram.py)."""
from typing import List, Optional
from database.sql import db
from models.sql_models import InstagramPost, InstagramExcluded, NoticiaInstagramLink
from .base import BaseDAO


class InstagramPostDAO(BaseDAO[InstagramPost]):
    def __init__(self):
        super().__init__(InstagramPost)

    def list_all(self, order_by=None) -> List[InstagramPost]:
        return InstagramPost.query.all()


class InstagramExcludedDAO(BaseDAO[InstagramExcluded]):
    def __init__(self):
        super().__init__(InstagramExcluded)

    def add_if_missing(self, ig_id: str) -> InstagramExcluded:
        existing = db.session.get(InstagramExcluded, ig_id)
        if existing:
            return existing
        excl = InstagramExcluded(ig_id=ig_id)
        db.session.add(excl)
        # No commit aquí; el caller decideix transacció
        return excl


class NoticiaInstagramLinkDAO(BaseDAO[NoticiaInstagramLink]):
    def __init__(self):
        super().__init__(NoticiaInstagramLink)
