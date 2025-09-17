from sqlalchemy import Column, DateTime
from sqlalchemy.sql import func

class TimestampMixin:
    """Adds created_at and updated_at columns to a SQLAlchemy model."""
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
