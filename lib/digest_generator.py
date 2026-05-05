"""
总笔记生成模块 — 按栏目整合所有单篇笔记，通过 AI 合并提炼
"""

import os
import re
import time
from datetime import datetime

import requests

from . import config_manager as cfg


# 总笔记包含的栏目（与分笔记前五项对应）
DIGEST_SECTIONS = [
    ("一", "核心概念与定义"),
    ("二", "论证角度与方法"),
    ("三", "写作技巧"),
    ("四", "常见问题与避坑"),
    ("五", "本节课要点总结"),
]

# 分笔记中不收入总笔记的栏目关键词
EXCLUDED_SECTIONS = ["素材积累", "专项写作指导"]


def _llm_merge_section(section_name: str, note_contents: list, api_key: str, model: str) -> str | None:
    """调用 LLM 将多篇笔记同一栏目的内容合并为一份精炼汇总。失败返回 None。"""
    if not note_contents:
        return None

    # 构建 user prompt：列出各笔记来源和内容
    sources_text = []
    for i, nc in enumerate(note_contents, 1):
        label = nc.get("date", "") or nc.get("title", "")
        content = nc.get("content", "")
        if not content.strip():
            continue
        sources_text.append(f"### 来源 {i}：{label}\n\n{content}")

    if not sources_text:
        return None

    all_sources = "\n\n---\n\n".join(sources_text)

    system_prompt = f"""你是一位经验丰富的语文教师，正在从多份作文讲评笔记中提取**通用的、可迁移的写作技能**，整理成一份能适用于各类写作任务的备考资料。

你收到的内容是同一个栏目（「{section_name}」）在多次课堂笔记中的记录。请完成以下工作：

1. **去重归类**：将相同或高度相似的知识点合并为一条，保留最完整、最清晰的表述
2. **分类组织**：按知识点内在逻辑重新组织，可分设子类目
3. **筛选过滤**：只保留**适用于各类写作的通用技能**（如论证方法、结构技巧、表达手法等），去掉仅针对某一篇具体作文题目或特定话题的内容
4. **补全完善**：如果某个概念在一处定义不完整而另一处有补充，整合为完整表述
5. **统一语气**：保持学术化、教师口吻，像一份精心编写的备考资料

要求：
- 必须去掉针对某一篇具体作文题目的审题、立意、写作框架等内容
- 只保留能用在任何作文题上的知识、方法、技巧、注意事项
- 不使用"笔记A说...笔记B说..."这种来源对比式写法
- 输出纯粹的 Markdown 内容，不要包含对合并过程的说明
- 保持结构化：合理使用标题、列表、加粗、引用块等格式"""

    user_message = f"""请将以下多份笔记中「{section_name}」栏目的内容合并整理为一份精炼的备考资料。

---

{all_sources}

---

请直接输出合并后的内容，无需说明合并过程。"""

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "max_tokens": 4096,
        "temperature": 0.3,
    }

    try:
        resp = requests.post(cfg.ENDPOINT, headers=headers, json=payload, timeout=180)
        resp.raise_for_status()
        data = resp.json()
        result = data["choices"][0]["message"]["content"]

        # 清理 think 标记
        result = re.sub(r'<think>.*?</think>', '', result, flags=re.DOTALL)
        result = re.sub(r'<thinking>.*?</thinking>', '', result, flags=re.DOTALL)

        return result.strip()
    except Exception:
        return None


def extract_title_from_note(filepath: str) -> str:
    """从笔记内容中提取标题"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            head = f.read(2000)
        for line in head.split("\n"):
            line = line.strip()
            if line.startswith("# ") and not line.startswith("## "):
                return line[2:].strip()
    except:
        pass
    return os.path.splitext(os.path.basename(filepath))[0]


def extract_date_from_filename(filepath: str) -> str:
    """从文件名中提取日期（YYYY-MM-DD）"""
    basename = os.path.basename(filepath)
    m = re.match(r'(\d{4}-\d{2}-\d{2})', basename)
    return m.group(1) if m else ""


def parse_note_sections(filepath: str) -> dict:
    """
    将单篇笔记解析为 {section_name: content} 字典
    只保留总笔记需要的5个栏目，跳过"素材积累""专项写作指导"
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except:
        return {}
    
    sections = {}
    current_section = None
    current_lines = []
    
    for line in content.split("\n"):
        if line.startswith("## "):
            # 保存上一节
            if current_section:
                sections[current_section] = _clean_section_content("\n".join(current_lines).strip())
            
            # 判断是否要跳过
            section_text = line[3:].strip()
            if any(excl in section_text for excl in EXCLUDED_SECTIONS):
                current_section = None
                current_lines = []
            else:
                # 提取栏目名（去掉编号前缀，如一、二、三、）
                clean_name = re.sub(r'^[一二三四五六七八九十]+、', '', section_text)
                clean_name = re.sub(r'（.*?）', '', clean_name).strip()
                current_section = clean_name
                current_lines = []
        else:
            if current_section is not None:
                current_lines.append(line)
    
    # 保存最后一节
    if current_section and current_lines:
        sections[current_section] = _clean_section_content("\n".join(current_lines).strip())
    
    return sections


def _clean_section_content(text: str) -> str:
    """清理章节内容（去多余空行、去末尾空行）"""
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _append_fallback_section(lines: list, section_contents: list):
    """降级模式：按来源罗列各笔记内容"""
    for sc in section_contents:
        source_label = sc["date"] if sc["date"] else sc["title"]
        lines.append(f"**{source_label}**:")
        lines.append("")
        lines.append(sc["content"])
        lines.append("")


def generate_digest(notes_folder: str, digest_name: str = "作文讲评",
                    api_key: str = None, model: str = None) -> str:
    """
    按栏目整合所有单篇笔记，生成总笔记
    
    流程:
      1. 读取所有单篇笔记
      2. 解析每篇为 {栏目: 内容} 字典
      3. 按栏目分组，合并内容
      4. 输出：栏目一（综合整理）> 栏目二（综合整理）> ...
    """
    from .note_generator import get_existing_notes
    
    note_files = get_existing_notes(notes_folder)
    
    if not note_files:
        return f"# 总笔记 · {digest_name}\n\n_暂无笔记，请先运行 run.py 整理PPT。_\n"
    
    # 按日期排序
    note_files.sort(key=lambda f: (
        extract_date_from_filename(f) or "9999-99-99",
        os.path.basename(f)
    ))
    
    # 构建笔记信息列表
    note_infos = []
    for fpath in note_files:
        title = extract_title_from_note(fpath)
        date = extract_date_from_filename(fpath)
        sections = parse_note_sections(fpath)
        note_infos.append({
            "filepath": fpath,
            "title": title,
            "date": date,
            "sections": sections,
        })
    
    # 开始构建总笔记内容
    lines = [
        f"# 总笔记 · {digest_name}",
        "",
        f"> 最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"> 共 {len(note_infos)} 篇笔记",
        "",
        "---",
        "",
    ]
    
    # 目录（列出来源笔记）
    lines.append("## 笔记目录")
    lines.append("")
    for i, info in enumerate(note_infos, 1):
        entry = f"  {i}. "
        if info["date"]:
            entry += f"{info['date']} "
        entry += f"{info['title']}"
        lines.append(entry)
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # 按栏目整合内容
    use_ai = bool(api_key and model)

    for idx, (num, section_name) in enumerate(DIGEST_SECTIONS, 1):
        lines.append(f"## {num}、{section_name}（综合整理）")
        lines.append("")

        # 收集所有笔记中该栏目的内容
        section_contents = []
        for info in note_infos:
            content = None
            for s_name, s_content in info["sections"].items():
                if section_name in s_name or s_name in section_name:
                    content = s_content
                    break

            if content and content.strip():
                section_contents.append({
                    "title": info["title"],
                    "date": info["date"],
                    "content": content,
                })

        if not section_contents:
            lines.append("_暂无相关笔记_")
        elif use_ai:
            # AI 合并提炼
            print(f"    → 正在AI合并栏目 ({idx}/{len(DIGEST_SECTIONS)}): {section_name}")
            merged = _llm_merge_section(section_name, section_contents, api_key, model)
            if merged:
                lines.append(merged)
            else:
                # 降级：按来源展示
                _append_fallback_section(lines, section_contents)
            time.sleep(0.3)
        else:
            _append_fallback_section(lines, section_contents)

        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def write_digest(notes_folder: str, digest_name: str = "作文讲评",
                 api_key: str = None, model: str = None):
    """生成并写入总笔记"""
    output_path = os.path.join(notes_folder, f"总笔记-{digest_name}.md")
    content = generate_digest(notes_folder, digest_name, api_key, model)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    
    return output_path
