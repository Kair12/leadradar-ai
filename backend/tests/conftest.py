import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["TASK_ALWAYS_EAGER"] = "true"
os.environ["DATABASE_PASSWORD_FILE"] = ""
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.core.database import Base, get_db
from app.main import app, local_limits


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        "sqlite:///" + str(tmp_path / "test.db"), connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    Session = sessionmaker(engine, expire_on_commit=False)

    def override():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override
    local_limits.clear()
    with TestClient(app) as c:
        c.db_factory = Session
        yield c
    app.dependency_overrides.clear()
    engine.dispose()
