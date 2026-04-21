"""
完整工作流集成测试

测试从创建任务到生成报告的完整流程。
"""

import pytest
from datetime import date

from app.core.inspector import get_inspector
from app.core.alert_engine import get_alert_engine
from app.core.report_generator import get_report_generator
from app.models.inspection import InspectionTask, InspectionResult, Report
from app.models.alert import AlertRule, Alert
from app.plugins.base import MetricStatus


class TestFullWorkflow:
    """完整工作流集成测试"""

    def test_create_task_and_execute(self, db_session, ssh_container, ssh_resource):
        """测试创建任务并执行巡检"""
        # 创建任务
        task = InspectionTask(
            name="集成测试任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            schedule="0 * * * *",
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        assert task.id is not None

        # 执行巡检
        inspector = get_inspector()
        result = inspector.inspect_resource(ssh_resource)

        # 保存结果
        db_result = InspectionResult(
            task_id=task.id,
            resource_id=ssh_resource.id,
            status=result.status.value,
            metrics=[m.model_dump() for m in result.metrics],
            message=result.message,
            duration=result.duration
        )
        db_session.add(db_result)
        db_session.commit()
        db_session.refresh(db_result)

        assert db_result.id is not None
        assert db_result.status in ["normal", "warning", "critical"]

        print(f"\n任务执行完成: task_id={task.id}, result_id={db_result.id}, status={db_result.status}")

    def test_full_workflow_with_alert(
        self,
        db_session,
        ssh_container,
        ssh_resource,
        sample_alert_rule
    ):
        """测试完整流程：创建任务 -> 执行 -> 告警 -> 报告"""
        # 1. 创建任务
        task = InspectionTask(
            name="完整流程测试",
            resource_id=ssh_resource.id,
            inspection_type="host",
            enabled=True
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        # 2. 执行巡检
        inspector = get_inspector()
        result = inspector.inspect_resource(ssh_resource)

        # 3. 保存结果
        db_result = InspectionResult(
            task_id=task.id,
            resource_id=ssh_resource.id,
            status=result.status.value,
            metrics=[m.model_dump() for m in result.metrics],
            message=result.message,
            duration=result.duration
        )
        db_session.add(db_result)
        db_session.commit()
        db_session.refresh(db_result)

        # 4. 检查告警
        alert_engine = get_alert_engine()
        alerts = alert_engine.check_result(db_session, result)

        print(f"\n告警数量: {len(alerts)}")
        for alert in alerts:
            print(f"  - {alert.content}")

        # 5. 生成报告
        report_generator = get_report_generator()
        report = report_generator.generate_daily_report(
            db_session,
            report_date=date.today()
        )

        assert report.id is not None
        assert report.summary is not None
        assert "total_resources" in report.summary

        print(f"\n报告生成: id={report.id}, title={report.title}")
        print(f"  健康度: {report.summary.get('health_score')}")

    def test_multiple_tasks_concurrent(self, db_session, ssh_container, ssh_resource, sample_resource):
        """测试多个任务并发执行"""
        # 创建多个任务
        tasks = []
        for i in range(3):
            task = InspectionTask(
                name=f"并发任务{i+1}",
                resource_id=ssh_resource.id,
                inspection_type="host",
                enabled=True
            )
            db_session.add(task)
            tasks.append(task)

        db_session.commit()

        # 并发执行
        inspector = get_inspector()
        resources = [ssh_resource, ssh_resource, ssh_resource]
        results = inspector.inspect_resources(resources)

        assert len(results) == 3

        for result in results:
            assert result.status in [MetricStatus.NORMAL, MetricStatus.WARNING, MetricStatus.CRITICAL]

        print(f"\n并发执行完成: {len(results)} 个任务")

    def test_alert_generation(self, db_session, sample_resource):
        """测试告警生成"""
        from app.plugins.base import Metric, MetricStatus

        # 创建告警规则
        rule = AlertRule(
            name="磁盘使用率告警",
            resource_type="host",
            metric_name="disk_usage",
            operator=">",
            threshold=80.0,
            level="critical",
            enabled=True
        )
        db_session.add(rule)
        db_session.commit()

        # 创建数据库巡检结果
        db_result = InspectionResult(
            resource_id=sample_resource.id,
            status="critical",
            metrics=[
                {"name": "disk_usage", "value": 95.0, "unit": "%", "status": "critical", "message": "磁盘使用率过高"}
            ],
            message="发现严重问题"
        )
        db_session.add(db_result)
        db_session.commit()
        db_session.refresh(db_result)

        # 检查告警
        alert_engine = get_alert_engine()
        alerts = alert_engine.check_result(db_session, db_result)

        # 验证告警生成
        assert len(alerts) >= 1
        assert alerts[0].level == "critical"
        assert "disk_usage" in alerts[0].content

        print(f"\n告警已生成: {alerts[0].content}")

    def test_report_with_no_results(self, db_session):
        """测试无结果时生成报告"""
        report_generator = get_report_generator()
        report = report_generator.generate_daily_report(
            db_session,
            report_date=date.today()
        )

        assert report.id is not None
        # 无结果时健康度应为 100
        assert report.summary["health_score"] == 100.0
        assert report.summary["total_resources"] == 0

        print(f"\n空报告生成: id={report.id}, health_score={report.summary['health_score']}")

    def test_workflow_with_disabled_task(self, db_session, ssh_container, ssh_resource):
        """测试禁用任务的工作流"""
        # 创建禁用的任务
        task = InspectionTask(
            name="禁用任务",
            resource_id=ssh_resource.id,
            inspection_type="host",
            enabled=False
        )
        db_session.add(task)
        db_session.commit()

        # 任务应该被创建但不会在调度器中执行
        assert task.enabled is False

        print(f"\n禁用任务创建: id={task.id}, enabled={task.enabled}")