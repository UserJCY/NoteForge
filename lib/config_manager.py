"""
配置管理 — 读写 config.json 和 processed.json
"""

import json
import os
from datetime import datetime


SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
PROCESSED_FILE = os.path.join(SCRIPT_DIR, "processed.json")


# ==================== 默认值 ====================
DEFAULT_MODEL = "qwen3.5-plus"
MODEL_OPTIONS = ["qwen3.5-plus", "qwen3.6-plus"]
DEFAULT_DIGEST_NAME = "作文讲评"
ENDPOINT = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"


# ==================== config.json ====================

def get_config():
    """读取 config.json，如果不存在则返回 None"""
    if not os.path.exists(CONFIG_FILE):
        return None
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"  ⚠️  读取 config.json 失败: {e}")
        return None


def save_config(config: dict):
    """保存 config.json"""
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print(f"  ✅ 配置已保存: {CONFIG_FILE}")


def config_exists() -> bool:
    """检查是否已配置"""
    return os.path.exists(CONFIG_FILE)


def validate_config(config: dict) -> bool:
    """验证配置完整性"""
    required = ["api_key", "model", "ppt_folder", "notes_folder"]
    missing = [k for k in required if k not in config or not config[k]]
    if missing:
        print(f"  ⚠️  配置缺少: {', '.join(missing)}")
        return False
    
    # 检查文件夹
    ppt = config.get("ppt_folder", "")
    notes = config.get("notes_folder", "")
    if not os.path.isdir(ppt):
        print(f"  ⚠️  PPT源文件夹不存在: {ppt}")
        return False
    if not os.path.isdir(notes):
        print(f"  ⚠️  笔记输出文件夹不存在: {notes}")
        return False
    return True


# ==================== processed.json ====================

def get_processed():
    """读取已处理文件列表"""
    if not os.path.exists(PROCESSED_FILE):
        return []
    try:
        with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except:
        return []


def save_processed(records: list):
    """保存已处理文件列表"""
    os.makedirs(os.path.dirname(PROCESSED_FILE), exist_ok=True)
    with open(PROCESSED_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def add_processed(ppt_filename: str):
    """添加一条处理记录"""
    records = get_processed()
    # 如果已存在先移除（用于 re-process）
    records = [r for r in records if r.get("filename") != ppt_filename]
    records.append({
        "filename": ppt_filename,
        "processed_date": datetime.now().strftime("%Y-%m-%d")
    })
    save_processed(records)


def remove_processed(ppt_filename: str):
    """移除一条处理记录（reprocess时用）"""
    records = get_processed()
    records = [r for r in records if r.get("filename") != ppt_filename]
    save_processed(records)
