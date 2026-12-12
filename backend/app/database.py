"""PostgreSQL қосылымы (SQLAlchemy engine, session, Base)."""
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL

# Constraint аттарын тұрақты ету (Alembic migration-дарға ыңғайлы)
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# pool_pre_ping: бұлттағы PostgreSQL ұйықтап қалған/үзілген қосылымдарды автоматты қалпына келтіреді.
# pool_recycle: тегін хостингтер ұзақ ашық тұрған қосылымды жабады -> 5 минут сайын жаңарту.
_engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("postgresql"):
    _engine_kwargs.update(pool_size=5, max_overflow=5, pool_recycle=300)

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    """FastAPI dependency: әр сұранысқа бір session, соңында жабылады."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
