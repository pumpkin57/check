from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class System(Base):
    """系统表模型"""
    __tablename__ = "systems"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    environments = relationship("Environment", back_populates="system", cascade="all, delete-orphan")
    # resources 关系将在 Resource 模型创建后添加

    def __repr__(self):
        return f"<System(id={self.id}, name={self.name})>"


class Environment(Base):
    """环境表模型"""
    __tablename__ = "environments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    system_id = Column(Integer, ForeignKey("systems.id"), nullable=True)
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    system = relationship("System", back_populates="environments")
    # resources 关系将在 Resource 模型创建后添加

    def __repr__(self):
        return f"<Environment(id={self.id}, name={self.name})>"