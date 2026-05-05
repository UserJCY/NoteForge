"""
笔记生成模块 — 将AI输出格式化为单篇 .md 文件
"""

import os
import re


def clean_ai_output(text: str) -> str:
    """清理AI输出的常见格式问题"""
    # 去掉外层代码块
    m = re.match(r'^```(?:markdown)?\s*\n(.*?)\n```\s*$', text.strip(), re.DOTALL)
    if m:
        text = m.group(1)
    # 合并多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def write_single_note(notes: str, output_path: str):
    """写入单篇笔记文件"""
    content = clean_ai_output(notes) + "\n"
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)


def get_existing_notes(notes_folder: str) -> list:
    """获取已存在的单篇笔记文件列表（用于生成总笔记）"""
    if not os.path.isdir(notes_folder):
        return []
    files = []
    for f in os.listdir(notes_folder):
        if f.endswith(".md") and f != "总笔记-作文讲评.md":
            # 排除总笔记自身
            fpath = os.path.join(notes_folder, f)
            if os.path.isfile(fpath):
                files.append(fpath)
    return sorted(files)
