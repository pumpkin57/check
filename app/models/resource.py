from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Resource(Base):
    """资源表模型"""
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    business_use = Column(String(100), nullable=False)  # 业务用途，必填
    display_name = Column(String(100))  # 展示名称，可选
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
    metric_configs = relationship("ResourceMetricConfig", back_populates="resource", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Resource(id={self.id}, name={self.name}, type={self.type})>"


class ResourceMetricConfig(Base):
    """资源监控指标配置"""
    __tablename__ = "resource_metric_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    resource_id = Column(Integer, ForeignKey("resources.id"), nullable=False)
    integration_id = Column(Integer, ForeignKey("integrations.id"))
    metric_name = Column(String(100), nullable=False)  # 指标名称
    custom_endpoint = Column(String(255))  # 可覆盖默认endpoint
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    resource = relationship("Resource", back_populates="metric_configs")
    integration = relationship("Integration")

    def __repr__(self):
        return f"<ResourceMetricConfig(id={self.id}, resource_id={self.resource_id}, metric_name={self.metric_name})>"