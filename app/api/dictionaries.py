from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.dictionary import Dictionary
from app.schemas.dictionary import DictionaryCreate, DictionaryUpdate, DictionaryResponse

router = APIRouter()


@router.post("/", response_model=DictionaryResponse)
def create_dictionary(dictionary: DictionaryCreate, db: Session = Depends(get_db)):
    """创建数据字典项"""
    # 检查 key 是否已存在
    existing = db.query(Dictionary).filter(Dictionary.key == dictionary.key).first()
    if existing:
        raise HTTPException(status_code=400, detail="字典键已存在")

    db_dict = Dictionary(**dictionary.model_dump())
    db.add(db_dict)
    db.commit()
    db.refresh(db_dict)
    return db_dict


@router.get("/", response_model=List[DictionaryResponse])
def list_dictionaries(
    name: Optional[str] = Query(None, description="按名称搜索"),
    key: Optional[str] = Query(None),
    enabled: Optional[bool] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出数据字典项，支持筛选"""
    query = db.query(Dictionary)

    if name:
        query = query.filter(Dictionary.name.ilike(f"%{name}%"))
    if key:
        query = query.filter(Dictionary.key.ilike(f"%{key}%"))
    if enabled is not None:
        query = query.filter(Dictionary.enabled == enabled)

    dictionaries = query.offset(skip).limit(limit).all()
    return dictionaries


@router.get("/{dictionary_id}", response_model=DictionaryResponse)
def get_dictionary(dictionary_id: int, db: Session = Depends(get_db)):
    """获取单个数据字典项"""
    dictionary = db.query(Dictionary).filter(Dictionary.id == dictionary_id).first()
    if not dictionary:
        raise HTTPException(status_code=404, detail="字典项不存在")
    return dictionary


@router.get("/by-key/{key}", response_model=DictionaryResponse)
def get_dictionary_by_key(key: str, db: Session = Depends(get_db)):
    """通过 key 获取数据字典项"""
    dictionary = db.query(Dictionary).filter(
        Dictionary.key == key,
        Dictionary.enabled == True
    ).first()
    if not dictionary:
        raise HTTPException(status_code=404, detail="字典项不存在或已禁用")
    return dictionary


@router.put("/{dictionary_id}", response_model=DictionaryResponse)
def update_dictionary(dictionary_id: int, dictionary: DictionaryUpdate, db: Session = Depends(get_db)):
    """更新数据字典项"""
    db_dict = db.query(Dictionary).filter(Dictionary.id == dictionary_id).first()
    if not db_dict:
        raise HTTPException(status_code=404, detail="字典项不存在")

    update_data = dictionary.model_dump(exclude_unset=True)

    # 如果更新 key，检查是否与其他项冲突
    if 'key' in update_data and update_data['key'] != db_dict.key:
        existing = db.query(Dictionary).filter(Dictionary.key == update_data['key']).first()
        if existing:
            raise HTTPException(status_code=400, detail="字典键已存在")

    for key, value in update_data.items():
        setattr(db_dict, key, value)

    db.commit()
    db.refresh(db_dict)
    return db_dict


@router.delete("/{dictionary_id}")
def delete_dictionary(dictionary_id: int, db: Session = Depends(get_db)):
    """删除数据字典项"""
    dictionary = db.query(Dictionary).filter(Dictionary.id == dictionary_id).first()
    if not dictionary:
        raise HTTPException(status_code=404, detail="字典项不存在")

    db.delete(dictionary)
    db.commit()
    return {"message": "字典项已删除"}