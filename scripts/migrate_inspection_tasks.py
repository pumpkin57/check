"""数据库迁移脚本：更新 inspection_tasks 表结构"""
import sqlite3
from pathlib import Path

# 找到数据库文件
db_path = Path(__file__).parent.parent / "inspection.db"

if not db_path.exists():
    print(f"数据库文件不存在: {db_path}")
    print("将在应用启动时自动创建新表结构")
    exit(0)

print(f"正在检查数据库: {db_path}")

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# 检查表结构
cursor.execute("PRAGMA table_info(inspection_tasks)")
columns = {col[1]: col for col in cursor.fetchall()}

changes = []

# 检查是否需要添加 system_id 列
if "system_id" not in columns:
    print("添加 system_id 列...")
    cursor.execute("ALTER TABLE inspection_tasks ADD COLUMN system_id INTEGER REFERENCES systems(id)")
    changes.append("system_id")
else:
    print("system_id 列已存在")

# 检查是否需要添加 environment_id 列
if "environment_id" not in columns:
    print("添加 environment_id 列...")
    cursor.execute("ALTER TABLE inspection_tasks ADD COLUMN environment_id INTEGER REFERENCES environments(id)")
    changes.append("environment_id")
else:
    print("environment_id 列已存在")

# 注意：SQLite 不支持 DROP COLUMN，保留 resource_id 列但不再使用
# 如果需要完全移除，需要重建表
if "resource_id" in columns:
    print("注意: resource_id 列已弃用但保留（SQLite 不支持 DROP COLUMN）")

if changes:
    conn.commit()
    print(f"迁移完成，添加了以下列: {', '.join(changes)}")
else:
    print("数据库已是最新结构，无需迁移")

conn.close()