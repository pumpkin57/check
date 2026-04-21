"""数据库迁移脚本：添加 remark 列到 resources 表"""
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

# 检查 remark 列是否存在
cursor.execute("PRAGMA table_info(resources)")
columns = [col[1] for col in cursor.fetchall()]

if "remark" in columns:
    print("remark 列已存在，无需迁移")
else:
    print("添加 remark 列...")
    cursor.execute("ALTER TABLE resources ADD COLUMN remark TEXT")
    conn.commit()
    print("迁移完成")

conn.close()