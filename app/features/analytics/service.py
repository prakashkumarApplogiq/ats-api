from __future__ import annotations

from sqlalchemy.orm import Session


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def seed_if_empty(self) -> None:
        # Requisition data is owned by the requisitions module / API; no legacy seed.
        return
