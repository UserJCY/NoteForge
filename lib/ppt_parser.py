"""
PPT解析模块 — 提取PPTX中的文本和嵌入图片
"""

import os
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


class SlideData:
    """单页幻灯片的数据"""
    def __init__(self, index: int):
        self.index = index          # 页码（1-based）
        self.text_blocks = []       # 文本块列表
        self.images = []            # 图片文件路径列表
    
    def has_images(self) -> bool:
        return len(self.images) > 0
    
    def __repr__(self):
        return f"<Slide {self.index}: {len(self.text_blocks)}文本, {len(self.images)}图片>"


def _extract_text_from_shape(shape) -> list:
    """从shape递归提取文本"""
    texts = []
    
    if shape.has_text_frame:
        for para in shape.text_frame.paragraphs:
            t = para.text.strip()
            if t:
                texts.append(t)
    
    if shape.has_table:
        table = shape.table
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(" | ".join(cells))
        if rows:
            sep = " | ".join(["---"] * len(table.columns))
            texts.append("\n".join([rows[0], sep] + rows[1:]))
    
    # 分组递归
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for child in shape.shapes:
            texts.extend(_extract_text_from_shape(child))
    
    # Group 在新版 python-pptx 中可能走 shapes 属性
    if hasattr(shape, 'shapes'):
        for child in shape.shapes:
            texts.extend(_extract_text_from_shape(child))
    
    return texts


def _get_image_ext(content_type: str) -> str:
    return {
        "image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif",
        "image/bmp": ".bmp", "image/tiff": ".tiff",
        "image/x-emf": ".emf", "image/x-wmf": ".wmf",
    }.get(content_type, ".png")


def _extract_images(slide, slide_index: int, output_dir: str) -> list:
    """提取幻灯片中的嵌入图片"""
    paths = []
    count = 0
    
    def do_shape(shape):
        nonlocal count
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            count += 1
            ext = _get_image_ext(shape.image.content_type)
            name = f"s{slide_index:02d}_i{count:02d}{ext}"
            fpath = os.path.join(output_dir, name)
            try:
                with open(fpath, "wb") as f:
                    f.write(shape.image.blob)
                paths.append(fpath)
            except Exception:
                pass
        elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for child in shape.shapes:
                do_shape(child)
    
    for shape in slide.shapes:
        do_shape(shape)
    
    return paths


def parse_pptx(pptx_path: str, temp_dir: str) -> list:
    """
    解析PPTX文件，返回 SlideData 列表
    
    返回: list[SlideData]
    """
    if not os.path.exists(pptx_path):
        raise FileNotFoundError(f"文件不存在: {pptx_path}")
    
    img_dir = os.path.join(temp_dir, "extracted_images")
    os.makedirs(img_dir, exist_ok=True)
    
    prs = Presentation(pptx_path)
    slides = []
    
    for idx, slide in enumerate(prs.slides, start=1):
        sd = SlideData(index=idx)
        
        # 提取文本
        for shape in slide.shapes:
            sd.text_blocks.extend(_extract_text_from_shape(shape))
        
        # 提取图片
        sd.images = _extract_images(slide, idx, img_dir)
        
        slides.append(sd)
    
    return slides


def cleanup_temp(temp_dir: str):
    """清理临时图片"""
    import shutil
    img_dir = os.path.join(temp_dir, "extracted_images")
    if os.path.exists(img_dir):
        shutil.rmtree(img_dir)
