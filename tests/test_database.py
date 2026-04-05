import pytest
from sqlalchemy import text
from app.database import get_db, engine, Base


def test_database_connection():
    """测试数据库连接"""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1


def test_get_db_session():
    """测试数据库会话获取"""
    db_gen = get_db()
    db = next(db_gen)
    assert db is not None
    try:
        next(db_gen)
    except StopIteration:
        pass