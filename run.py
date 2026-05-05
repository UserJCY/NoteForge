#!/usr/bin/env python3
"""
NoteForge — 日常运行

用法:
    python run.py                          扫描并处理新PPT
    python run.py --status                 只统计，不处理
    python run.py --reprocess <完整文件名>   重新处理指定PPT
    python run.py --reprocess all           重新处理全部
"""

import os
import sys
from datetime import datetime

# 确保能找到 lib 模块
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from lib import ui
from lib.config_manager import (
    get_config, validate_config, config_exists,
    get_processed, add_processed, remove_processed
)
from lib.ppt_parser import parse_pptx, cleanup_temp
from lib.ai_processor import generate_notes
from lib.note_generator import write_single_note
from lib.digest_generator import write_digest


TEMP_DIR = os.path.join(SCRIPT_DIR, "tmp")


def print_banner():
    print()
    ui.box("NoteForge")
    ui.info("PPT 作文评讲 → 笔记整理工具")
    print(ui.separator())
    print()


def get_md_filename(ppt_path: str, today: str) -> str:
    """生成单篇笔记文件名：日期-原标题.md"""
    basename = os.path.splitext(os.path.basename(ppt_path))[0]
    # 去掉文件名中不安全的字符
    safe = "".join(c for c in basename if c.isalnum() or c in " _-（）()，。、")
    return f"{today}-{safe}.md"


def list_ppt_files(folder: str) -> list:
    """扫描文件夹下所有 .pptx 文件"""
    if not os.path.isdir(folder):
        return []
    files = []
    for f in os.listdir(folder):
        if f.lower().endswith(".pptx") and os.path.isfile(os.path.join(folder, f)):
            files.append(f)
    return sorted(files)


def categorize_ppt(ppt_files: list, processed: list) -> tuple:
    """将PPT分为已处理和待处理两组"""
    processed_names = {r.get("filename", "") for r in processed}
    done = []
    pending = []
    for f in ppt_files:
        if f in processed_names:
            done.append(f)
        else:
            pending.append(f)
    return done, pending


def process_single_ppt(ppt_path: str, config: dict, today: str, index: int, total: int) -> str:
    """处理单个PPT，返回笔记文件路径"""
    ppt_name = os.path.basename(ppt_path)
    
    print()
    ui.info(f"[{index}/{total}] {ppt_name}")
    print(ui.separator("-"))
    
    # Step 1: 解析PPT
    ui.progress("解析PPT...")
    try:
        slides = parse_pptx(ppt_path, TEMP_DIR)
        total_slides = len(slides)
        total_images = sum(1 for s in slides if s.images)
        ui.progress_done()
        ui.info(f"  共 {total_slides} 页, {total_images} 页含图片")
    except Exception as e:
        ui.progress_done("❌")
        ui.error(f"PPT解析失败: {e}")
        return None
    
    # Step 2: AI分析
    ui.info("AI分析中...")
    try:
        notes = generate_notes(
            slides,
            api_key=config["api_key"],
            model=config["model"],
            vl_model=config.get("vl_model", "qwen3.5-plus")
        )
        ui.done("AI分析完成")
    except Exception as e:
        ui.error(f"AI分析失败: {e}")
        return None
    
    # Step 3: 生成笔记
    md_name = get_md_filename(ppt_path, today)
    md_path = os.path.join(config["notes_folder"], md_name)
    
    write_single_note(notes, md_path)
    ui.done(f"笔记已生成: {md_name}")
    
    # Step 4: 更新处理记录
    add_processed(ppt_name)
    
    # 清理临时文件
    cleanup_temp(TEMP_DIR)
    
    return md_path


def run_main():
    """日常处理流程"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # ── 读取配置 ──
    config = get_config()
    if not config:
        ui.error("未检测到配置，请先运行: python setup.py")
        sys.exit(1)
    
    if not validate_config(config):
        ui.warn("配置不完整或路径错误，请运行: python setup.py --config")
        sys.exit(1)
    
    ppt_folder = config["ppt_folder"]
    notes_folder = config["notes_folder"]
    digest_name = config.get("digest_name", "作文讲评")
    
    # ── 扫描PPT ──
    print_banner()
    ui.info(f"配置: {ppt_folder} → {notes_folder}")
    ui.info(f"日期: {today}")
    print()
    
    all_ppts = list_ppt_files(ppt_folder)
    if not all_ppts:
        ui.info("PPT源文件夹中没有 .pptx 文件")
        sys.exit(0)
    
    processed_records = get_processed()
    done_list, pending_list = categorize_ppt(all_ppts, processed_records)
    
    # ── 展示统计 ──
    ui.heading("扫描结果")
    print()
    if done_list:
        ui.info(f"✅ 已处理 ({len(done_list)}个):")
        for f in done_list[:5]:
            ui.info(f"  · {f}")
        if len(done_list) > 5:
            ui.info(f"  ... 还有 {len(done_list)-5} 个")
        print()
    
    if pending_list:
        ui.info(f"🔵 待处理 ({len(pending_list)}个):")
        for f in pending_list:
            ui.info(f"  · {f}")
        print()
    
    if not pending_list:
        ui.done("没有新的PPT需要处理")
        sys.exit(0)
    
    # ── 确认 ──
    if not ui.ask(f"发现 {len(pending_list)} 个新PPT，开始整理？", "Y"):
        ui.info("已取消")
        sys.exit(0)
    
    # ── 逐个处理 ──
    print()
    ui.heading("处理进度")
    
    processed_count = 0
    for i, ppt_name in enumerate(pending_list, 1):
        ppt_path = os.path.join(ppt_folder, ppt_name)
        result = process_single_ppt(ppt_path, config, today, i, len(pending_list))
        if result:
            processed_count += 1
    
    # ── 生成总笔记 ──
    if processed_count > 0:
        print()
        ui.heading("更新总笔记")
        try:
            digest_path = write_digest(notes_folder, digest_name,
                                        config["api_key"], config["model"])
            ui.done(f"总笔记已更新: {os.path.basename(digest_path)}")
        except Exception as e:
            ui.error(f"总笔记生成失败: {e}")

    # ── 最终摘要 ──
    print()
    print(ui.separator())
    print()
    ui.info(f"📊 本次处理: {processed_count} 个新PPT")
    ui.info(f"   跳过: {len(done_list)} 个已处理")
    
    if processed_count > 0:
        print()
        ui.info("📄 新笔记:")
        for ppt_name in pending_list:
            md_name = get_md_filename(os.path.join(ppt_folder, ppt_name), today)
            ui.info(f"   · {md_name}")
        print()
        ui.info(f"📄 总笔记: 总笔记-{digest_name}.md")
    
    print()
    ui.done("完成！")


def run_status():
    """只显示统计，不处理"""
    config = get_config()
    if not config:
        ui.error("未检测到配置")
        sys.exit(1)
    
    ppt_folder = config.get("ppt_folder", "")
    if not os.path.isdir(ppt_folder):
        ui.error(f"PPT源文件夹不存在: {ppt_folder}")
        sys.exit(1)
    
    all_ppts = list_ppt_files(ppt_folder)
    processed_records = get_processed()
    done_list, pending_list = categorize_ppt(all_ppts, processed_records)
    
    print()
    ui.info(f"📊 NoteForge 状态")
    print(ui.separator("-"))
    ui.info(f"PPT源文件夹: {ppt_folder}")
    ui.info(f"笔记输出文件夹: {config.get('notes_folder', '?')}")
    ui.info(f"模型: {config.get('model', '?')}")
    print()
    ui.info(f"共 {len(all_ppts)} 个 .pptx 文件")
    ui.info(f"✅ 已处理: {len(done_list)}")
    ui.info(f"🔵 待处理: {len(pending_list)}")
    
    if pending_list:
        print()
        ui.info("待处理文件:")
        for f in pending_list:
            ui.info(f"  · {f}")
    
    print()


def run_reprocess(target: str):
    """重新处理指定PPT"""
    config = get_config()
    if not config:
        ui.error("未检测到配置")
        sys.exit(1)
    
    ppt_folder = config.get("ppt_folder", "")
    today = datetime.now().strftime("%Y-%m-%d")
    
    if target == "all":
        # 重新处理全部
        if not ui.ask("将重新处理所有已处理的PPT，确认？", "N"):
            ui.info("已取消")
            sys.exit(0)
        
        from lib.config_manager import save_processed
        save_processed([])
        ui.done("已清空处理记录")
        run_main()
        return
    
    # 重新处理单个文件
    ppt_path = os.path.join(ppt_folder, target)
    if not os.path.exists(ppt_path):
        # 尝试自动补全 .pptx
        ppt_path = os.path.join(ppt_folder, target + ".pptx")
        if not os.path.exists(ppt_path):
            ui.error(f"文件不存在: {target}")
            ui.info(f"请在以下文件中确认:\n    {ppt_folder}")
            sys.exit(1)
    
    # 从已处理记录移除
    remove_processed(os.path.basename(ppt_path))
    ui.info(f"已移除处理记录: {target}")
    
    # 当作新文件处理
    from lib.ppt_parser import parse_pptx, cleanup_temp
    print()
    ui.info(f"重新处理: {target}")
    result = process_single_ppt(ppt_path, config, today, 1, 1)
    
    if result:
        # 更新总笔记
        notes_folder = config.get("notes_folder", "")
        digest_name = config.get("digest_name", "作文讲评")
        digest_path = write_digest(notes_folder, digest_name,
                                    config["api_key"], config["model"])
        ui.done(f"总笔记已更新: {os.path.basename(digest_path)}")
        print()
        ui.done("重新处理完成！")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="NoteForge — 日常运行",
        usage="python run.py [--status | --reprocess <文件名>]"
    )
    parser.add_argument("--status", action="store_true",
                        help="只显示统计信息，不处理")
    parser.add_argument("--reprocess", nargs="?", const=None, default=None,
                        metavar="FILENAME",
                        help="重新处理指定PPT（输入完整文件名，或 all 重新处理全部）")
    
    args = parser.parse_args()
    
    if args.reprocess is not None:
        if args.reprocess is None:
            # --reprocess 后没跟参数
            print()
            ui.warn("请指定要重新处理的文件名，例如:")
            ui.info("  python run.py --reprocess 作文评讲-议论文论证方法.pptx")
            ui.info("  python run.py --reprocess all")
            print()
            sys.exit(1)
        run_reprocess(args.reprocess)
    elif args.status:
        run_status()
    else:
        run_main()


if __name__ == "__main__":
    main()
