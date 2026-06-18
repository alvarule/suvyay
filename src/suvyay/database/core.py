from typing import Annotated, Generator

from fastapi import Depends
from sqlalchemy import create_engine, Column, DateTime
from sqlalchemy.orm import Session, sessionmaker, declarative_base
from sqlalchemy.sql import func
from dotenv import load_dotenv
from os import getenv


load_dotenv()

# SQLAlchemy engine (core DB connection interface)
engine = create_engine(getenv("DATABASE_URL"))

# Session factory for creating DB sessions
SessionLocal = sessionmaker(
    autoflush=False, 
    autocommit=False, 
    bind=engine,
    expire_on_commit=False
)

# Base class for all ORM models
BaseORM = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session.

    Yields:
        Session: Active database session

    Ensures:
        - Session is properly closed after request lifecycle
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


class BaseModel(BaseORM):
    """
    Abstract base model providing common timestamp fields.

    All ORM models should inherit from this class.

    Columns:
        created_at:
            Timestamp when the record was created (set by database).

        updated_at:
            Timestamp when the record was last updated.
            Automatically updated on modification.
    """
    
    __abstract__ = True

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    def __repr__(self):
        return f"<{self.__class__.__name__}>"
