"""Transactionally adopt the existing schema as versioned migrations."""
from sqlalchemy import Column, Integer, MetaData, Table, select, text

from .database import Base, Record, RevokedSession, User, engine

versions = Table("schema_migrations", MetaData(), Column("version", Integer, primary_key=True))


def migrate(selected_engine):
    with selected_engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(46780213)"))
        versions.create(conn, checkfirst=True)
        existing = set(conn.scalars(select(versions.c.version)))
        if existing - {1, 2}:
            raise RuntimeError("Unsupported application schema version")
        if 1 not in existing:
            Base.metadata.create_all(conn, tables=[User.__table__, Record.__table__])
            conn.execute(versions.insert().values(version=1))
        if 2 not in existing:
            RevokedSession.__table__.create(conn, checkfirst=True)
            conn.execute(versions.insert().values(version=2))


if __name__ == "__main__":
    migrate(engine)
