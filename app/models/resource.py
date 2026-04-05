from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Resource(Base):
    """资源表模型"""
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # host/database/middleware/certificate/storage
    host = Column(String(255))
    port = Column(Integer)
    credentials = Column(JSON)  # JSON格式存储，敏感信息加密
    tags = Column(JSON)  # JSON格式标签
    system_id = Column(Integer, ForeignKey("systems.id"))
    environment_id = Column(Integer, ForeignKey("environments.id"))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    system = relationship("System", backref="resources")
    environment = relationship("Environment", backref="resources")
    # inspection_tasks 和 inspection_results 关系将在创建相应模型后添加

    def __repr__(self):
        return f"<Resource(id={self.id}, name={self.name}, type={self.type})>"