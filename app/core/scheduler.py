"""
调度器核心模块

使用 APScheduler 实现巡检任务的定时调度。
"""

import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.base import JobLookupError

from app.database import SyncSessionLocal
from app.models.inspection import InspectionTask, InspectionResult
from app.models.resource import Resource
from app.models.alert import AlertRule, Alert
from app.core.inspector import get_inspector
from app.core.alert_engine import get_alert_engine
from app.plugins.base import MetricStatus

logger = logging.getLogger(__name__)


def execute_inspection_task(task_id: int) -> None:
    """
    被 APScheduler 调用的任务执行函数
    支持批量巡检指定系统+环境下的所有资源

    Args:
        task_id: 巡检任务ID
    """
    db = SyncSessionLocal()
    try:
        # 从数据库获取 InspectionTask
        task = db.query(InspectionTask).filter(
            InspectionTask.id == task_id
        ).first()

        if not task:
            logger.error(f"任务不存在: task_id={task_id}")
            return

        # 检查任务是否启用
        if not task.enabled:
            logger.info(f"任务已禁用，跳过执行: task_id={task_id}, name={task.name}")
            return

        # 根据系统+环境获取所有资源
        resources = db.query(Resource).filter(
            Resource.system_id == task.system_id,
            Resource.environment_id == task.environment_id,
            Resource.enabled == True
        ).all()

        if not resources:
            logger.warning(
                f"该系统+环境下没有启用的资源: system_id={task.system_id}, "
                f"environment_id={task.environment_id}"
            )
            return

        logger.info(
            f"开始执行巡检任务: task_id={task_id}, name={task.name}, "
            f"system={task.system.name if task.system else None}, "
            f"environment={task.environment.name if task.environment else None}, "
            f"resources_count={len(resources)}"
        )

        # 调用 Inspector.inspect_resources() 批量巡检
        inspector = get_inspector()
        results = inspector.inspect_resources(resources)

        # 保存所有结果
        saved_results = []
        for result in results:
            # 保存 InspectionResult 到数据库
            inspection_result = InspectionResult(
                task_id=task_id,
                resource_id=result.resource_id,
                status=result.status.value,
                metrics=[metric.model_dump() for metric in result.metrics],
                message=result.message,
                duration=result.duration
            )
            db.add(inspection_result)
            saved_results.append(inspection_result)

        db.commit()

        # 调用告警引擎检查所有结果
        alert_engine = get_alert_engine()
        total_alerts = 0
        for result in results:
            alerts = alert_engine.check_result(db, result)
            total_alerts += len(alerts)

        logger.info(
            f"巡检任务完成: task_id={task_id}, resources_checked={len(results)}, "
            f"alerts_count={total_alerts}"
        )

    except Exception as e:
        logger.exception(f"执行巡检任务失败: task_id={task_id}, error={e}")
        db.rollback()
    finally:
        db.close()


class SchedulerService:
    """调度器服务类"""

    def __init__(self):
        self._scheduler: Optional[BackgroundScheduler] = None
        self._started = False

    def start(self) -> None:
        """启动调度器"""
        if self._started:
            logger.warning("调度器已经启动")
            return

        self._scheduler = BackgroundScheduler()
        self._scheduler.start()
        self._started = True
        logger.info("调度器已启动")

    def stop(self) -> None:
        """停止调度器"""
        if not self._started or not self._scheduler:
            logger.warning("调度器未启动")
            return

        self._scheduler.shutdown(wait=False)
        self._started = False
        logger.info("调度器已停止")

    def add_job(self, task: InspectionTask) -> str:
        """
        添加任务到调度器

        Args:
            task: 巡检任务对象

        Returns:
            str: job_id
        """
        if not self._scheduler:
            raise RuntimeError("调度器未初始化，请先调用 start()")

        if not task.schedule:
            raise ValueError(f"任务 {task.id} 没有配置调度表达式")

        # 使用 task_id 作为 job_id，方便管理
        job_id = f"inspection_task_{task.id}"

        try:
            # 解析 cron 表达式
            trigger = CronTrigger.from_crontab(task.schedule)

            self._scheduler.add_job(
                execute_inspection_task,
                trigger=trigger,
                id=job_id,
                args=[task.id],
                name=task.name,
                replace_existing=True
            )

            logger.info(f"添加调度任务: job_id={job_id}, schedule={task.schedule}")
            return job_id

        except Exception as e:
            logger.error(f"添加调度任务失败: task_id={task.id}, error={e}")
            raise

    def remove_job(self, job_id: str) -> None:
        """
        移除任务

        Args:
            job_id: 任务ID
        """
        if not self._scheduler:
            raise RuntimeError("调度器未初始化，请先调用 start()")

        try:
            self._scheduler.remove_job(job_id)
            logger.info(f"移除调度任务: job_id={job_id}")
        except JobLookupError:
            logger.warning(f"任务不存在: job_id={job_id}")

    def update_job(self, task: InspectionTask) -> None:
        """
        更新任务（重新调度）

        Args:
            task: 巡检任务对象
        """
        job_id = f"inspection_task_{task.id}"

        # 先移除现有任务
        try:
            self.remove_job(job_id)
        except Exception:
            pass  # 忽略不存在的任务

        # 如果任务启用且有调度配置，重新添加
        if task.enabled and task.schedule:
            self.add_job(task)

    def reload_jobs(self) -> None:
        """重载所有启用的任务"""
        if not self._scheduler:
            raise RuntimeError("调度器未初始化，请先调用 start()")

        db = SyncSessionLocal()
        try:
            # 移除所有现有的巡检任务
            for job in self._scheduler.get_jobs():
                if job.id.startswith("inspection_task_"):
                    try:
                        self._scheduler.remove_job(job.id)
                    except JobLookupError:
                        pass

            # 获取所有启用的任务
            tasks = db.query(InspectionTask).filter(
                InspectionTask.enabled == True
            ).all()

            added_count = 0
            for task in tasks:
                if task.schedule:
                    try:
                        self.add_job(task)
                        added_count += 1
                    except Exception as e:
                        logger.error(f"重载任务失败: task_id={task.id}, error={e}")

            logger.info(f"重载任务完成: 共加载 {added_count} 个任务")

        finally:
            db.close()

    def get_jobs(self) -> list:
        """
        获取所有调度任务

        Returns:
            list: 任务列表
        """
        if not self._scheduler:
            return []

        jobs = []
        for job in self._scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run_time": job.next_run_time,
                "trigger": str(job.trigger)
            })
        return jobs

    @property
    def is_running(self) -> bool:
        """检查调度器是否正在运行"""
        return self._started and self._scheduler is not None and self._scheduler.running


# 全局调度器实例
_scheduler: Optional[SchedulerService] = None


def get_scheduler() -> SchedulerService:
    """获取全局调度器实例（单例模式）"""
    global _scheduler
    if _scheduler is None:
        _scheduler = SchedulerService()
    return _scheduler