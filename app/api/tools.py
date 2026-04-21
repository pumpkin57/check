"""
工具API路由
"""
from fastapi import APIRouter, Depends, UploadFile, File
from pydantic import BaseModel
from typing import Optional, List
from app.utils.ssh_key import (
    check_ssh_key_exists,
    generate_ssh_key,
    get_public_key,
    distribute_ssh_key
)
import csv
import io

router = APIRouter()


class SSHKeyDistributeRequest(BaseModel):
    """SSH公钥分发请求"""
    host: str
    port: int = 22
    username: str
    password: str


class SSHKeyStatusResponse(BaseModel):
    """SSH密钥状态响应"""
    exists: bool
    key_path: Optional[str] = None
    public_key: Optional[str] = None


class BatchResult(BaseModel):
    """批量分发结果"""
    host: str
    port: int
    username: str
    success: bool
    message: str


@router.get("/ssh-key/status", response_model=SSHKeyStatusResponse)
def get_ssh_key_status():
    """获取SSH密钥状态"""
    exists, key_path = check_ssh_key_exists()

    if exists:
        success, pub_key = get_public_key()
        return {
            "exists": True,
            "key_path": key_path,
            "public_key": pub_key if success else None
        }

    return {
        "exists": False,
        "key_path": key_path,
        "public_key": None
    }


@router.post("/ssh-key/generate")
def create_ssh_key():
    """生成SSH密钥对"""
    success, message = generate_ssh_key()
    if success:
        return {"success": True, "message": message}
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=message)


@router.post("/ssh-key/distribute")
def distribute_key(request: SSHKeyDistributeRequest):
    """分发SSH公钥到目标机器"""
    success, message = distribute_ssh_key(
        host=request.host,
        port=request.port,
        username=request.username,
        password=request.password
    )

    if success:
        return {"success": True, "message": message}
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=message)


@router.post("/ssh-key/batch-distribute", response_model=List[BatchResult])
async def batch_distribute_key(file: UploadFile = File(...)):
    """
    批量分发SSH公钥
    上传CSV文件，格式：host,port,username,password
    """
    # 检查密钥是否存在
    exists, _ = check_ssh_key_exists()
    if not exists:
        # 生成密钥
        success, msg = generate_ssh_key()
        if not success:
            from fastapi import HTTPException
            raise HTTPException(status_code=500, detail=msg)

    # 读取文件内容
    content = await file.read()

    # 尝试解码
    try:
        text_content = content.decode('utf-8')
    except UnicodeDecodeError:
        text_content = content.decode('gbk')

    results = []

    # 解析CSV
    reader = csv.reader(io.StringIO(text_content))
    for row_num, row in enumerate(reader, 1):
        # 跳过空行和标题行
        if not row or (row_num == 1 and row[0].lower() in ['host', 'ip', '主机']):
            continue

        # 解析行
        try:
            if len(row) >= 4:
                host = row[0].strip()
                port = int(row[1].strip()) if row[1].strip() else 22
                username = row[2].strip()
                password = row[3].strip()
            elif len(row) == 1:
                # 只有一列，可能是用逗号分隔的字符串
                parts = row[0].split(',')
                if len(parts) >= 4:
                    host = parts[0].strip()
                    port = int(parts[1].strip()) if parts[1].strip() else 22
                    username = parts[2].strip()
                    password = parts[3].strip()
                else:
                    results.append(BatchResult(
                        host=f"行{row_num}",
                        port=0,
                        username="",
                        success=False,
                        message=f"格式错误：需要 host,port,username,password"
                    ))
                    continue
            else:
                results.append(BatchResult(
                    host=f"行{row_num}",
                    port=0,
                    username="",
                    success=False,
                    message=f"格式错误：字段不足"
                ))
                continue

            # 执行分发
            success, message = distribute_ssh_key(host, port, username, password)
            results.append(BatchResult(
                host=host,
                port=port,
                username=username,
                success=success,
                message=message
            ))
        except Exception as e:
            results.append(BatchResult(
                host=f"行{row_num}",
                port=0,
                username="",
                success=False,
                message=f"处理错误：{str(e)}"
            ))

    return results