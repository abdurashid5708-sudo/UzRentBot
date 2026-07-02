import os
from sqlalchemy import JSON, Text, TypeDecorator

_is_sqlite = os.environ.get("DATABASE_URL", "").startswith("sqlite")


class JSONB(TypeDecorator):
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(JSON())
        from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
        return dialect.type_descriptor(PG_JSONB())


class TSVector(TypeDecorator):
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(Text())
        from sqlalchemy.dialects.postgresql import TSVECTOR
        return dialect.type_descriptor(TSVECTOR())
