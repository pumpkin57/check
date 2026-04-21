"""
报告生成器单元测试
"""

import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session

from app.core.report_generator import ReportGenerator, get_report_generator
from app.models.inspection import Report, InspectionResult
from app.models.resource import Resource


class TestReportGeneratorSingleton:
    """测试单例模式"""

    def test_singleton_returns_same_instance(self):
        """单例应返回同一实例"""
        gen1 = get_report_generator()
        gen2 = get_report_generator()
        assert gen1 is gen2

    def test_singleton_direct_creation(self):
        """直接创建也应返回同一实例"""
        gen1 = ReportGenerator()
        gen2 = ReportGenerator()
        assert gen1 is gen2


class TestCalculateHealthScore:
    """测试健康度评分计算"""

    def setup_method(self):
        """每个测试方法前创建生成器实例"""
        self.generator = ReportGenerator()

    def test_all_normal(self):
        """全部正常应得满分"""
        score = self.generator._calculate_health_score(10, 10, 0, 0)
        assert score == 100.0

    def test_all_critical(self):
        """全部严重应得零分"""
        score = self.generator._calculate_health_score(10, 0, 0, 10)
        assert score == 0.0

    def test_all_warning(self):
        """全部警告应得50分"""
        score = self.generator._calculate_health_score(10, 0, 10, 0)
        assert score == 50.0

    def test_mixed_status(self):
        """混合状态应正确计算"""
        # 5 normal (500), 3 warning (150), 2 critical (0) = 650/10 = 65
        score = self.generator._calculate_health_score(10, 5, 3, 2)
        assert score == 65.0

    def test_zero_total(self):
        """无资源时默认100分"""
        score = self.generator._calculate_health_score(0, 0, 0, 0)
        assert score == 100.0

    def test_single_resource_normal(self):
        """单个正常资源"""
        score = self.generator._calculate_health_score(1, 1, 0, 0)
        assert score == 100.0

    def test_single_resource_critical(self):
        """单个严重资源"""
        score = self.generator._calculate_health_score(1, 0, 0, 1)
        assert score == 0.0

    def test_rounding(self):
        """测试四舍五入"""
        # 7 normal (700), 2 warning (100), 1 critical (0) = 800/10 = 80.0
        score = self.generator._calculate_health_score(10, 7, 2, 1)
        assert score == 80.0


class TestCalculateSummary:
    """测试统计摘要计算"""

    def setup_method(self):
        self.generator = ReportGenerator()

    def test_empty_results(self):
        """空结果列表"""
        summary = self.generator._calculate_summary([])
        assert summary["total_resources"] == 0
        assert summary["normal"] == 0
        assert summary["warning"] == 0
        assert summary["critical"] == 0
        assert summary["health_score"] == 100.0

    def test_normal_results(self):
        """正常结果"""
        results = [
            Mock(status="normal"),
            Mock(status="normal"),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["total_resources"] == 2
        assert summary["normal"] == 2
        assert summary["warning"] == 0
        assert summary["critical"] == 0
        assert summary["health_score"] == 100.0

    def test_warning_results(self):
        """警告结果"""
        results = [
            Mock(status="warning"),
            Mock(status="warning"),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["total_resources"] == 2
        assert summary["normal"] == 0
        assert summary["warning"] == 2
        assert summary["critical"] == 0
        assert summary["health_score"] == 50.0

    def test_critical_results(self):
        """严重结果"""
        results = [
            Mock(status="critical"),
            Mock(status="critical"),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["total_resources"] == 2
        assert summary["normal"] == 0
        assert summary["warning"] == 0
        assert summary["critical"] == 2
        assert summary["health_score"] == 0.0

    def test_mixed_results(self):
        """混合状态结果"""
        results = [
            Mock(status="normal"),
            Mock(status="warning"),
            Mock(status="critical"),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["total_resources"] == 3
        assert summary["normal"] == 1
        assert summary["warning"] == 1
        assert summary["critical"] == 1
        # (100 + 50 + 0) / 3 = 50.0
        assert summary["health_score"] == 50.0

    def test_none_status_as_normal(self):
        """None状态视为正常"""
        results = [
            Mock(status=None),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["normal"] == 1

    def test_unknown_status_as_normal(self):
        """未知状态视为正常"""
        results = [
            Mock(status="unknown"),
        ]
        summary = self.generator._calculate_summary(results)
        assert summary["normal"] == 1


class TestGroupResultsByResourceType:
    """测试按资源类型分组"""

    def setup_method(self):
        self.generator = ReportGenerator()

    def test_empty_results(self):
        """空结果列表"""
        mock_db = Mock()
        content = self.generator._group_results_by_resource_type(mock_db, [])
        assert content["hosts"] == []
        assert content["databases"] == []
        assert content["middleware"] == []

    def test_host_resources(self):
        """主机资源分组"""
        mock_db = Mock()
        mock_resource = Mock()
        mock_resource.id = 1
        mock_resource.name = "服务器A"
        mock_resource.type = "host"
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_resource]

        results = [
            Mock(resource_id=1, status="normal", metrics=[{"name": "cpu"}], message="OK")
        ]

        content = self.generator._group_results_by_resource_type(mock_db, results)

        assert len(content["hosts"]) == 1
        assert content["hosts"][0]["resource_name"] == "服务器A"
        assert content["hosts"][0]["status"] == "normal"

    def test_database_resources(self):
        """数据库资源分组"""
        mock_db = Mock()
        mock_resource = Mock()
        mock_resource.id = 2
        mock_resource.name = "数据库A"
        mock_resource.type = "database"
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_resource]

        results = [
            Mock(resource_id=2, status="warning", metrics=[], message="连接数高")
        ]

        content = self.generator._group_results_by_resource_type(mock_db, results)

        assert len(content["databases"]) == 1
        assert content["databases"][0]["resource_name"] == "数据库A"

    def test_mixed_resource_types(self):
        """混合资源类型"""
        mock_db = Mock()

        mock_host = Mock()
        mock_host.id = 1
        mock_host.name = "服务器A"
        mock_host.type = "host"

        mock_db_res = Mock()
        mock_db_res.id = 2
        mock_db_res.name = "数据库A"
        mock_db_res.type = "database"

        mock_middleware = Mock()
        mock_middleware.id = 3
        mock_middleware.name = "Redis"
        mock_middleware.type = "middleware"

        mock_db.query.return_value.filter.return_value.all.return_value = [
            mock_host, mock_db_res, mock_middleware
        ]

        results = [
            Mock(resource_id=1, status="normal", metrics=[], message=""),
            Mock(resource_id=2, status="warning", metrics=[], message=""),
            Mock(resource_id=3, status="critical", metrics=[], message=""),
        ]

        content = self.generator._group_results_by_resource_type(mock_db, results)

        assert len(content["hosts"]) == 1
        assert len(content["databases"]) == 1
        assert len(content["middleware"]) == 1

    def test_missing_resource(self):
        """资源不存在时跳过"""
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.all.return_value = []

        results = [
            Mock(resource_id=999, status="normal", metrics=[], message="")
        ]

        content = self.generator._group_results_by_resource_type(mock_db, results)

        # 所有分类应为空
        assert content["hosts"] == []
        assert content["databases"] == []


class TestGenerateTitle:
    """测试标题生成"""

    def setup_method(self):
        self.generator = ReportGenerator()

    def test_title_without_filters(self):
        """无过滤条件的标题"""
        mock_db = Mock()
        title = self.generator._generate_title(
            date(2026, 4, 6),
            None,
            None,
            mock_db
        )
        assert title == "巡检日报 2026-04-06"

    def test_title_with_system(self):
        """带系统的标题"""
        mock_db = Mock()

        mock_system = Mock()
        mock_system.name = "系统A"

        mock_db.query.return_value.filter.return_value.first.return_value = mock_system

        title = self.generator._generate_title(
            date(2026, 4, 6),
            1,
            None,
            mock_db
        )
        assert "[系统A]" in title
        assert "2026-04-06" in title

    def test_title_with_environment(self):
        """带环境的标题"""
        mock_db = Mock()

        mock_env = Mock()
        mock_env.name = "生产"

        mock_db.query.return_value.filter.return_value.first.return_value = mock_env

        title = self.generator._generate_title(
            date(2026, 4, 6),
            None,
            1,
            mock_db
        )
        assert "(生产)" in title

    def test_title_with_both_filters(self):
        """同时带系统和环境"""
        mock_db = Mock()

        # 设置两个查询的返回值
        mock_system = Mock()
        mock_system.name = "系统A"

        mock_env = Mock()
        mock_env.name = "生产"

        # 设置返回序列
        mock_db.query.side_effect = [
            Mock(**{"filter.return_value.first.return_value": mock_system}),
            Mock(**{"filter.return_value.first.return_value": mock_env}),
        ]

        title = self.generator._generate_title(
            date(2026, 4, 6),
            1,
            1,
            mock_db
        )
        assert "[系统A]" in title
        assert "(生产)" in title


class TestGenerateDailyReport:
    """测试日报生成"""

    def test_generate_report_empty_results(self):
        """空结果时生成报告"""
        generator = ReportGenerator()
        mock_db = Mock()

        # 模拟查询返回空结果 - 需要正确设置链式调用
        query_mock = Mock()
        filter_mock = Mock()
        filter_mock.all.return_value = []
        query_mock.filter.return_value = filter_mock
        mock_db.query.return_value = query_mock

        # 模拟添加报告
        mock_report = Mock(id=1, title="测试报告")
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock(side_effect=lambda x: setattr(x, 'id', 1))

        report = generator.generate_daily_report(mock_db, report_date=date(2026, 4, 6))

        assert report is not None
        assert mock_db.add.called
        assert mock_db.commit.called

    def test_generate_report_with_filters(self):
        """带过滤条件生成报告"""
        generator = ReportGenerator()
        mock_db = Mock()

        # 模拟带 join 的查询
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.filter.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()

        report = generator.generate_daily_report(
            mock_db,
            system_id=1,
            environment_id=1,
            report_date=date(2026, 4, 6)
        )

        # 验证 join 和 filter 被调用
        assert mock_query.join.called


class TestGetReport:
    """测试获取报告"""

    def test_get_existing_report(self):
        """获取存在的报告"""
        generator = ReportGenerator()
        mock_db = Mock()

        mock_report = Mock(id=1, title="测试报告")
        mock_db.query.return_value.filter.return_value.first.return_value = mock_report

        report = generator.get_report(mock_db, 1)
        assert report.id == 1

    def test_get_nonexistent_report(self):
        """获取不存在的报告"""
        generator = ReportGenerator()
        mock_db = Mock()

        mock_db.query.return_value.filter.return_value.first.return_value = None

        report = generator.get_report(mock_db, 999)
        assert report is None


class TestListReports:
    """测试列出报告"""

    def test_list_reports_no_filter(self):
        """无过滤列出"""
        generator = ReportGenerator()
        mock_db = Mock()

        mock_reports = [Mock(id=1), Mock(id=2)]
        mock_query = Mock()
        mock_query.order_by.return_value.offset.return_value.limit.return_value.all.return_value = mock_reports
        mock_db.query.return_value = mock_query

        reports = generator.list_reports(mock_db)
        assert len(reports) == 2

    def test_list_reports_with_filters(self):
        """带过滤列出"""
        generator = ReportGenerator()
        mock_db = Mock()

        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
        mock_db.query.return_value = mock_query

        reports = generator.list_reports(
            mock_db,
            report_date=date(2026, 4, 6),
            system_id=1,
            environment_id=1
        )

        # 验证 filter 被调用多次
        assert mock_query.filter.called