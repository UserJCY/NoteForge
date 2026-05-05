"""
AI处理模块 — 调用阿里百炼 API（VL 图片理解 + 文本 LLM 笔记整理）
"""

import base64
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from PIL import Image

from . import config_manager as cfg


# 默认 VL 提示词
VL_PROMPT = "请提取这张图片中的所有文字信息和关键内容。如果有作文或批注截图，请逐字准确提取。"


def test_connection(api_key: str, model: str) -> bool:
    """测试 API 连接是否正常"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": "回复OK表示连接正常。"}
        ],
        "max_tokens": 10,
    }
    try:
        resp = requests.post(cfg.ENDPOINT, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        return True
    except Exception:
        return False


def _vl(image_path: str, api_key: str, model: str) -> str:
    """调用VL模型描述一张图片"""
    img = Image.open(image_path)
    if img.mode == "RGBA":
        img = img.convert("RGB")
    img.thumbnail((2048, 2048), Image.LANCZOS)
    
    ext = Path(image_path).suffix.lower()
    fmt = "JPEG" if ext in (".jpg", ".jpeg") else "PNG"
    
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode()
    mime = f"image/{fmt.lower()}"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                {"type": "text", "text": VL_PROMPT}
            ]
        }],
        "max_tokens": 2048,
        "temperature": 0.1,
    }
    
    resp = requests.post(cfg.ENDPOINT, headers=headers, json=payload, timeout=180)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _llm(contents: str, api_key: str, model: str, as_vl: bool = False) -> str:
    """调用文本LLM"""
    system_prompt = """你是一位经验丰富的语文教师，正在将作文评讲PPT的内容整理成学生可直接用于复习和备考的结构化笔记。

请严格按照以下要求输出：

## 格式规范
- 使用 Markdown 格式
- 标题层级：一级标题用 `#`（笔记标题），二级标题用 `##`（大项），三级标题用 `###`（子项）
- 正文分点：用 `-` 或 `1.` 列表，可嵌套多级
- 重点内容用 **加粗** 标注
- 关键句式/例句用 `> 引用块` 标注
- 表格用 Markdown 表格（如有需要）

## 笔记结构（按PPT内容灵活调整，但必须包含以下所有栏目）

### 一、核心概念与定义
- 准确理解本次作文的核心关键词，界定内涵与边界
- 明确概念"是什么"与"不是什么"，指出容易混淆的概念
- 提取材料中的关键限定词，解释其在文中的作用

### 二、论证角度与方法
- 从哪些维度展开论证（如能力、人格、意义等不同角度）
- 每个角度的阐释要点
- 可用的论证方法示例（道理论证、假设论证、对比论证、比喻论证等）
- 可用的句式模板，举出具体的例句

### 三、写作技巧
- 段落结构范式（如论点句+阐释句+事例分析+总结句）
- 逻辑词和过渡句的使用建议
- 开头/结尾写法建议
- 语言表达注意事项

### 四、常见问题与避坑
- 概念偷换风险
- 偏题/跑题陷阱
- 论据使用误区
- 结构问题
- 其他常见扣分点

### 五、本节课要点总结
- 最核心的2-3个要点
- 考场应用提醒

### 六、素材积累（好词好句与论据素材）
- 名言警句及使用场景
- 优秀表达句式，可模仿的段落
- 正面论据示例及使用要点
- 反面论据/反例构建思路
- 素材选择的注意事项（新鲜度、典型性、时代感等）

### 七、专项写作指导
- 针对本次作文题目，给出具体的写作建议
- 审题要点：如何准确理解题目意图
- 立意方向：可以从哪些角度切入
- 写作框架建议：段落安排建议
- 特别提醒：本次题目最容易踩的坑

## 风格说明
- 语言正式、精确，像教师整理的备考资料
- 内容详尽，不遗漏PPT中的重要内容
- 对图片内容（作文截图、批注等）要准确转述关键信息
- 每个知识点都要解释清楚，不止列标题
- 对于写作方法类内容，要有具体可操作的句式/模板示例"""

    user_message = f"""下面是一次作文评讲PPT的全部内容（含文本和图片描述）。请根据这些内容，整理成一份供学生复习使用的详细笔记。

---

{contents}

---

请按照上述要求的七个栏目整理成笔记，使用Markdown格式输出。"""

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
        "max_tokens": 8192,
        "temperature": 0.3,
    }
    
    resp = requests.post(cfg.ENDPOINT, headers=headers, json=payload, timeout=300)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def describe_slide_images(slide_data, api_key: str, vl_model: str) -> str:
    """对于含图片的页，调用VL模型提取内容"""
    if not slide_data.images:
        return ""
    
    descriptions = []
    for img_path in slide_data.images:
        try:
            desc = _vl(img_path, api_key, vl_model)
            descriptions.append(f"[图片内容]:\n{desc}")
        except Exception as e:
            descriptions.append(f"[图片识别失败]: {e}")
        time.sleep(0.3)  # 限流保护
    
    return "\n\n".join(descriptions)


def generate_slide_summary(slide_data, api_key: str, vl_model: str) -> str:
    """生成一页PPT的完整内容摘要"""
    parts = [f"## 第{slide_data.index}页"]
    
    # 文本内容
    text_content = "\n".join(slide_data.text_blocks)
    if text_content.strip():
        parts.append("文本内容:")
        parts.append(text_content)
    
    # 图片内容
    if slide_data.images:
        parts.append("图片内容:")
        img_desc = describe_slide_images(slide_data, api_key, vl_model)
        parts.append(img_desc)
    
    return "\n".join(parts)


def generate_notes(slides_data: list, api_key: str, model: str, vl_model: str) -> str:
    """
    完整流程：逐页分析 → LLM 整理 → 返回 Markdown
    """
    total = len(slides_data)
    img_slides = sum(1 for s in slides_data if s.images)
    print(f"    → 共 {total} 页, 其中 {img_slides} 页含图片")

    # Step 1: 并行处理所有幻灯片（VL 调用是 IO 密集型）
    slide_contents = [None] * total
    done_count = 0

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            pool.submit(generate_slide_summary, slide, api_key, vl_model): i
            for i, slide in enumerate(slides_data)
        }
        for future in as_completed(futures):
            idx = futures[future]
            try:
                slide_contents[idx] = future.result()
            except Exception as e:
                slide_contents[idx] = f"## 第{idx+1}页\n\n_处理失败: {e}_"
            done_count += 1
            print(f"    → 进度: {done_count}/{total} 页")

    all_content = "\n---\n".join(slide_contents)

    # Step 2: 调用LLM整理
    print(f"    → 正在整理笔记结构...")
    notes = _llm(all_content, api_key, model)

    # 清理可能的 think 标记
    import re
    notes = re.sub(r'<think>.*?</think>', '', notes, flags=re.DOTALL)
    notes = re.sub(r'<thinking>.*?</thinking>', '', notes, flags=re.DOTALL)

    return notes.strip()
