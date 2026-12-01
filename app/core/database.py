from sqlmodel import Session, create_engine

from app.core.config import settings
from app.models import Membership, Organization, Project, Task, User  # noqa: F401

engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
)


def get_session():
    with Session(engine) as session:
        yield session
