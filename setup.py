#!/usr/bin/env python3
"""
NoteForge — 首次配置

用法:
    python setup.py              首次配置
    python setup.py --config     修改已有配置
    python setup.py --help       查看帮助
"""

import os
import sys

# 确保能找到 lib 模块
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from lib import ui
from lib.config_manager import (
    get_config, save_config, config_exists, MODEL_OPTIONS, DEFAULT_MODEL, ENDPOINT
)
from lib.ai_processor import test_connection


def print_banner():
    """画启动 banner"""
    print()
    ui.box("NoteForge")
    ui.info("PPT 作文评讲 → 笔记整理工具")
    print()
    print(ui.separator())
    print()


def run_setup(is_reconfig: bool = False):
    """配置流程"""
    print_banner()
    
    if is_reconfig:
        ui.info("修改配置模式 — 将重新走完全部流程")
        print()
    
    # ── Step 1: API 配置 ──
    ui.heading("Step 1/3: API 配置")
    print()
    
    # 模型选择
    ui.info("可选模型:")
    for i, m in enumerate(MODEL_OPTIONS, 1):
        ui.info(f"  {i}. {m}")
    ui.info(f"  或输入其他阿里百炼支持的模型名")
    print()
    
    model = ui.ask_input("使用的模型", default=DEFAULT_MODEL)
    
    # API Key
    api_key = ""
    while not api_key:
        api_key = ui.ask_input("阿里百炼 API Key")
        if not api_key:
            ui.warn("API Key 不能为空")
            continue
        
        # 连接测试
        print()
        ui.info("正在测试 API 连接...")
        if test_connection(api_key, model):
            ui.done(f"连接成功！模型 {model} 响应正常")
        else:
            ui.error(f"连接失败，请检查 API Key 和模型名是否正确")
            print()
            if ui.ask("重试", "Y"):
                api_key = ""
                continue
            else:
                ui.warn("跳过测试，配置将继续")
        print()
    
    # ── Step 2: 文件夹配置 ──
    ui.heading("Step 2/3: 文件夹配置")
    print()
    
    ppt_folder = ui.ask_path("PPT 源文件夹路径")
    notes_folder = ui.ask_path("笔记输出文件夹路径")
    print()
    
    # ── Step 3: 命名配置 ──
    ui.heading("Step 3/3: 命名配置")
    print()
    
    digest_name = ui.ask_input("总笔记文件名", default="作文讲评")
    print()
    
    # ── 保存 ──
    config = {
        "api_key": api_key,
        "model": model,
        "ppt_folder": ppt_folder,
        "notes_folder": notes_folder,
        "digest_name": digest_name,
    }
    
    save_config(config)
    
    # 初始化 processed.json（如果不存在）
    from lib.config_manager import save_processed
    processed_path = os.path.join(SCRIPT_DIR, "processed.json")
    if not os.path.exists(processed_path):
        save_processed([])
        ui.done(f"已创建处理记录: processed.json")
    
    print()
    print(ui.separator())
    print()
    ui.done("配置完成！现在可以运行:")
    ui.info("  python run.py       ← 开始整理笔记")
    print()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="NoteForge — 首次配置工具",
        usage="python setup.py [--config]"
    )
    parser.add_argument("--config", action="store_true",
                        help="修改已有配置")
    args = parser.parse_args()
    
    if args.config:
        if not config_exists():
            ui.warn("尚未配置，直接进入首次配置流程")
            print()
        run_setup(is_reconfig=True)
    else:
        if config_exists():
            print()
            ui.info("检测到已有配置:")
            cfg = get_config()
            ui.bullet([
                f"模型: {cfg.get('model', '?')}",
                f"PPT源文件夹: {cfg.get('ppt_folder', '?')}",
                f"笔记输出文件夹: {cfg.get('notes_folder', '?')}",
            ])
            print()
            msg = "是否重新配置？(这将覆盖原有设置)"
            if ui.ask(msg, "N"):
                run_setup(is_reconfig=True)
            else:
                ui.info("已取消")
        else:
            run_setup()


if __name__ == "__main__":
    main()
