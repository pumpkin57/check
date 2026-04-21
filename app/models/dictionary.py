from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Dictionary(Base):
    """数据字典模型"""
    __tablename__ = "dictionaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)  # 配置名称
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(String(500))
    description = Column(String(500))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Dictionary(id={self.id}, name={self.name}, key={self.key})>"