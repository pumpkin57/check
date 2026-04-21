from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class InspectionTaskResource(Base):
    """巡检任务-资源关联表"""
    __tablename__ = "inspection_task_resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id", ondelete="CASCADE"), nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    task = relationship("InspectionTask", back_populates="task_resources")
    resource = relationship("Resource")


class InspectionTask(Base):
    """巡检任务表"""
    __tablename__ = "inspection_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    system_id = Column(Integer, ForeignKey("systems.id"))  # 关联系统
    environment_id = Column(Integer, ForeignKey("environments.id"))  # 关联环境
    inspection_type = Column(String(50))
    schedule = Column(String(100))  # Cron表达式
    status = Column(String(20), default='idle')  # idle/running
    last_run_at = Column(DateTime)  # 上次运行时间
    last_run_status = Column(String(20))  # success/failed/partial
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    system = relationship("System")
    environment = relationship("Environment")
    results = relationship("InspectionResult", back_populates="task", cascade="all, delete-orphan")
    task_resources = relationship("InspectionTaskResource", back_populates="task", cascade="all, delete-orphan")


class InspectionResult(Base):
    """巡检结果表"""
    __tablename__ = "inspection_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("inspection_tasks.id"))
    task_name = Column(String(100))  # 任务名称
    system_name = Column(String(100))  # 所属系统
    environment_name = Column(String(100))  # 所属环境
    resource_id = Column(Integer, ForeignKey("resources.id"))
    resource_name = Column(String(100))  # 资源名称
    status = Column(String(20))  # normal/warning/critical
    task_status = Column(String(20))  # success/failed 任务状态
    metrics = Column(JSON)  # JSON格式的指标数据
    message = Column(Text)
    executed_at = Column(DateTime, server_default=func.now())
    finished_at = Column(DateTime)  # 结束时间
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