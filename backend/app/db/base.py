# This file is used by Alembic to discover the database models.
# Import all the models here so that they are registered with SQLAlchemy's metadata.

from app.db.session import Base  # noqa
from app.db.models.user import User  # noqa
from app.db.models.content import Content, ContentChunk  # noqa
from app.db.models.taxonomy import Subject, Topic  # noqa
