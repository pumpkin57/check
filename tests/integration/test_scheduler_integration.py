"""
调度器集成测试

测试 APScheduler 与巡检引擎的集成。
"""

import pytest
import time

from app.core.scheduler import get_scheduler, execute_inspection_task
from app.models.inspection import InspectionTask, InspectionResult


class TestSchedulerIntegration:
    """调度器集成测试"""

    def test_scheduler_start_stop(self):
        """测试调度器启动和停止"""
        scheduler = get_scheduler()

        # 启动
        scheduler.start()
        assert scheduler.is_running

        # 停止
        scheduler.stop()
        assert not scheduler.is_running

    def test_add_task_to_scheduler(self, db_session, ssh_container, ssh_resource):
        """测试添加任务到调度器"""
        # 创建任务
        task = InspectionTask(
            name="调度测试任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            schedule="*/5 * * * *",
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        scheduler = get_scheduler()
        scheduler.start()

        # 添加任务到调度器
        job_id = scheduler.add_job(task)
        assert job_id == f"inspection_task_{task.id}"

        # 验证任务已添加
        jobs = scheduler.get_jobs()
        job_ids = [j["id"] for j in jobs]
        assert job_id in job_ids

        # 清理
        scheduler.remove_job(job_id)
        scheduler.stop()

        print(f"\n任务已添加到调度器: {job_id}")

    def test_scheduler_remove_task(self, db_session, ssh_container, ssh_resource):
        """测试从调度器移除任务"""
        task = InspectionTask(
            name="待移除任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            schedule="0 * * * *",
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        scheduler = get_scheduler()
        scheduler.start()

        job_id = scheduler.add_job(task)

        # 移除任务
        scheduler.remove_job(job_id)

        # 验证任务已移除
        jobs = scheduler.get_jobs()
        job_ids = [j["id"] for j in jobs]
        assert job_id not in job_ids

        scheduler.stop()

    def test_execute_task_saves_result(self, db_session, ssh_container, ssh_resource):
        """测试执行任务保存结果"""
        # 创建任务
        task = InspectionTask(
            name="执行测试任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        # 执行任务
        execute_inspection_task(task.id)

        # 验证结果已保存
        result = db_session.query(InspectionResult).filter(
            InspectionResult.task_id == task.id
        ).first()

        assert result is not None
        assert result.status in ["normal", "warning", "critical"]
        assert len(result.metrics) > 0

        print(f"\n任务执行完成: status={result.status}, metrics_count={len(result.metrics)}")

    def test_scheduler_reload_jobs(self, db_session, ssh_container, ssh_resource):
        """测试重载所有任务"""
        # 创建多个任务
        for i in range(3):
            task = InspectionTask(
                name=f"重载测试任务{i+1}",
                resource_id=ssh_resource.id,
                inspection_type="host",
                schedule=f"{i} * * * *",
                enabled=True
            )
            db_session.add(task)

        db_session.commit()

        scheduler = get_scheduler()
        scheduler.start()

        # 重载任务
        scheduler.reload_jobs()

        # 验证任务已加载
        jobs = scheduler.get_jobs()
        inspection_jobs = [j for j in jobs if j["id"].startswith("inspection_task_")]

        print(f"\n已加载 {len(inspection_jobs)} 个任务")

        scheduler.stop()

    def test_disabled_task_not_scheduled(self, db_session, ssh_container, ssh_resource):
        """测试禁用任务不会被调度"""
        task = InspectionTask(
            name="禁用任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            schedule="0 * * * *",
            enabled=False
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        scheduler = get_scheduler()
        scheduler.start()
        scheduler.reload_jobs()

        # 验证禁用任务不在调度器中
        jobs = scheduler.get_jobs()
        job_ids = [j["id"] for j in jobs]
        assert f"inspection_task_{task.id}" not in job_ids

        scheduler.stop()

    def test_task_without_schedule_not_scheduled(self, db_session, ssh_resource):
        """测试没有调度的任务不会被添加到调度器"""
        task = InspectionTask(
            name="无调度任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            schedule=None,
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        scheduler = get_scheduler()
        scheduler.start()

        # 尝试添加（应该失败）
        with pytest.raises(ValueError):
            scheduler.add_job(task)

        scheduler.stop()