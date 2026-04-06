"""插件管理器模块"""

import importlib
import inspect
import logging
from pathlib import Path
from typing import Optional

from app.plugins.base import InspectionPlugin

logger = logging.getLogger(__name__)


class PluginManager:
    """插件管理器"""

    def __init__(self, plugin_dirs: list[str] | None = None):
        self.plugin_dirs = plugin_dirs or ["app/plugins/builtin"]
        self._plugins: dict[str, InspectionPlugin] = {}
        self._type_mapping: dict[str, list[str]] = {}

    def discover(self) -> None:
        """发现并加载所有插件"""
        for plugin_dir in self.plugin_dirs:
            self._scan_directory(Path(plugin_dir))
        logger.info(f"已加载 {len(self._plugins)} 个插件")

    def _scan_directory(self, directory: Path) -> None:
        """扫描目录查找插件"""
        # 获取项目根目录（包含 app 目录的父目录）
        project_root = Path(__file__).parent.parent.parent

        # 将相对路径转换为绝对路径
        if not directory.is_absolute():
            directory = project_root / directory

        if not directory.exists():
            logger.warning(f"插件目录不存在: {directory}")
            return

        for py_file in directory.rglob("*.py"):
            if py_file.name.startswith("_"):
                continue
            # 计算相对于项目根目录的模块路径
            rel_path = py_file.relative_to(project_root)
            module_path = str(rel_path.with_suffix("")).replace("/", ".").replace("\\", ".")
            try:
                self._load_plugin_from_module(module_path)
            except (ImportError, ModuleNotFoundError) as e:
                logger.warning(f"加载插件失败 {module_path}: {e}")

    def _load_plugin_from_module(self, module_path: str) -> None:
        """从模块加载插件类"""
        module = importlib.import_module(module_path)

        for name, obj in inspect.getmembers(module, inspect.isclass):
            # 先检查是否是类，再检查是否是 InspectionPlugin 的子类
            if not inspect.isclass(obj):
                continue
            if not issubclass(obj, InspectionPlugin) or obj is InspectionPlugin:
                continue
            plugin = obj()
            if plugin.name:
                if plugin.name in self._plugins:
                    logger.warning(f"插件名称冲突: {plugin.name} 被覆盖")
                self._plugins[plugin.name] = plugin
                if plugin.resource_type not in self._type_mapping:
                    self._type_mapping[plugin.resource_type] = []
                self._type_mapping[plugin.resource_type].append(plugin.name)

    def get_plugin(self, name: str) -> Optional[InspectionPlugin]:
        """根据名称获取插件"""
        return self._plugins.get(name)

    def get_plugins_by_type(self, resource_type: str) -> list[InspectionPlugin]:
        """根据资源类型获取插件列表"""
        names = self._type_mapping.get(resource_type, [])
        return [self._plugins[n] for n in names]

    def list_plugins(self) -> list[dict]:
        """列出所有插件信息"""
        return [
            {"name": p.name, "version": p.version, "resource_type": p.resource_type}
            for p in self._plugins.values()
        ]

    def reload(self) -> None:
        """重新加载所有插件"""
        self._plugins.clear()
        self._type_mapping.clear()
        self.discover()


_plugin_manager: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """获取全局插件管理器实例"""
    global _plugin_manager
    if _plugin_manager is None:
        _plugin_manager = PluginManager()
        _plugin_manager.discover()
    return _plugin_manager