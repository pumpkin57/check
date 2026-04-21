"""
初始化数据字典默认配置项

运行方式：python scripts/init_dictionaries.py
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import SyncSessionLocal, init_db
from app.models.dictionary import Dictionary


def init_dictionaries():
    """初始化默认数据字典项"""
    # 先确保数据库表已创建
    init_db()
    print("数据库表初始化完成")

    db = SyncSessionLocal()

    default_items = [
        {
            'key': 'ssh_key_path',
            'value': '/etc/ssh/keys/id_rsa',
            'description': 'SSH私钥统一存储路径，用于主机巡检连接',
            'category': 'ssh',
            'enabled': True
        },
        {
            'key': 'ssh_key_passphrase',
            'value': '',
            'description': 'SSH私钥密码（如有），留空表示无密码',
            'category': 'ssh',
            'enabled': True
        },
        {
            'key': 'default_timeout',
            'value': '30',
            'description': '默认连接超时时间（秒）',
            'category': 'general',
            'enabled': True
        },
        {
            'key': 'max_retry_count',
            'value': '3',
            'description': '连接失败最大重试次数',
            'category': 'general',
            'enabled': True
        }
    ]

    try:
        for item in default_items:
            # 检查是否已存在
            existing = db.query(Dictionary).filter(Dictionary.key == item['key']).first()
            if existing:
                print(f"字典项 '{item['key']}' 已存在，跳过")
                continue

            dict_item = Dictionary(**item)
            db.add(dict_item)
            print(f"创建字典项 '{item['key']}'")

        db.commit()
        print("\n数据字典初始化完成！")

    except Exception as e:
        print(f"初始化失败: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == '__main__':
    print("开始初始化数据字典...")
    init_dictionaries()