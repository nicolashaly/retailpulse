from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.session import engine, get_db
from app.main import app


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Sesión envuelta en una transacción que se revierte al final: la BD queda intacta."""
    try:
        connection = engine.connect()
    except OperationalError:
        pytest.skip("PostgreSQL no disponible: docker compose up -d db && alembic upgrade head")
    transaction = connection.begin()
    # Con create_savepoint, el commit() del servicio solo libera un SAVEPOINT;
    # el rollback final deshace todo lo que hizo el test.
    session = Session(
        bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Cliente HTTP cuya dependencia get_db usa la sesión transaccional del test."""
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()
