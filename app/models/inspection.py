from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class InspectionTask(Base):
    """巡检任务表"""
    __tablename__ = "inspection_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id"))
    inspection_type = Column(String(50))
    schedule = Column(String(100))  # Cron表达式
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    resource = relationship("Resource", backref="inspection_tasks")
    results = relationship("InspectionResult", back_populates="task", cascade="all, delete-orphan")


class InspectionResult(Base):
    """巡检结果表"""
    __tablename__ = "inspection_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id"))
    resource_id = Column(Integer, ForeignKey("resources.id"))
    status = Column(String(20))  # normal/warning/critical
    metrics = Column(JSON)  # JSON格式的指标数据
    message = Column(Text)
    executed_at = Column(DateTime, server_default=func.now())
    duration = Column(Integer)  # 执行耗时(ms)

    # 关系
    task = relationship("InspectionTask", back_populates="results")
    resource = relationship("Resource", backref="inspection_results")
    alerts = relationship("Alert", back_populates="result", cascade="all, delete-orphan")


class InspectionItem(Base):
    """巡检项配置表"""
    __tablename__ = "inspection_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    check_script = Column(Text)
    description = Column(String(500))
    default_threshold = Column(JSON)
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class Report(Base):
    """报告表"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200))
    system_id = Column(Integer, ForeignKey("systems.id"))
    environment_id = Column(Integer, ForeignKey("environments.id"))
    date = Column(Date)
    summary = Column(JSON)
    content = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())