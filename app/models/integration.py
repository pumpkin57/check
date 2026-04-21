from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Integration(Base):
    """伙伴接口模型 - 用于对接外部系统"""
    __tablename__ = "integrations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), index=True)  # monitor/api/custom
    base_url = Column(String(255))
    auth_type = Column(String(20), default='none')  # none/basic/token/api_key/oauth2
    auth_config = Column(JSON)  # 认证配置详情
    headers = Column(JSON)  # 自定义请求头
    timeout = Column(Integer, default=30)
    enabled = Column(Boolean, default=True, nullable=False)
    description = Column(String(500))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    metrics = relationship("IntegrationMetric", back_populates="integration", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Integration(id={self.id}, name={self.name}, type={self.type})>"


class IntegrationMetric(Base):
    """集成系统指标配置"""
    __tablename__ = "integration_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    integration_id = Column(Integer, ForeignKey("integrations.id"), nullable=False)
    name = Column(String(100), nullable=False)  # cpu_usage, memory_usage, disk_usage...
    display_name = Column(String(100))  # 显示名称
    endpoint = Column(String(255))  # /api/metrics/cpu
    method = Column(String(10), default='GET')
    unit = Column(String(20))  # %, MB, ms
    description = Column(String(500))
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    integration = relationship("Integration", back_populates="metrics")

    def __repr__(self):
        return f"<IntegrationMetric(id={self.id}, name={self.name})>"