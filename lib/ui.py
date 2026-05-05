"""
终端UI工具 — 输出美化、进度反馈
"""

import sys
import shutil


def get_terminal_width() -> int:
    """获取终端宽度"""
    try:
        return shutil.get_terminal_size().columns
    except:
        return 80


def separator(char: str = "=") -> str:
    """画分割线"""
    width = min(get_terminal_width(), 80)
    return char * width


def box(text: str, width: int = 30):
    """用框包裹的文字块（直接打印）"""
    inner = width - 4  # 去掉边框占位
    if len(text) > inner:
        text = text[:inner]
    pad = max(0, inner - len(text))
    left = pad // 2
    right = pad - left
    left += 1
    right += 1
    print(f"  /{'=' * (width - 2)}\\")
    print(f"  |{' ' * left}{text}{' ' * right}|")
    print(f"  \\{'=' * (width - 2)}/")


def heading(text: str):
    """带分隔线的标题"""
    print(f"\n  -- {text} --")


def info(text: str):
    """普通信息"""
    print(f"  {text}")


def done(text: str):
    """成功标记"""
    print(f"  [OK] {text}")


def warn(text: str):
    """警告"""
    print(f"  [!] {text}")


def error(text: str):
    """错误"""
    print(f"  [X] {text}")


def progress(text: str, status: str = "...", end: str = ""):
    """进度行（不换行）"""
    print(f"    {text} {status}", end=end, flush=True)


def progress_done(symbol: str = "✅"):
    """结束进度行"""
    print(f" {symbol}")


def bullet(items: list, symbol: str = "·"):
    """列表输出"""
    for item in items:
        print(f"    {symbol} {item}")


def ask(question: str, default: str = "Y") -> bool:
    """
    询问确认，返回 True/False
    默认值 Y 表示直接回车 = Yes
    """
    options = f"({default.upper()}/{'n' if default.upper() == 'Y' else 'y'})"
    prompt = f"  ? {question} {options} > "
    try:
        resp = input(prompt).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return default.upper() == "Y"
    
    if not resp:
        return default.upper() == "Y"
    return resp in ("y", "yes")


def ask_input(question: str, default: str = None, allow_empty: bool = False) -> str:
    """
    询问输入，返回字符串
    """
    if default:
        prompt = f"  ? {question} (默认: {default}) > "
    else:
        prompt = f"  ? {question} > "
    
    while True:
        try:
            resp = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return default if default else ""
        
        if not resp and default:
            return default
        if not resp and allow_empty:
            return ""
        if not resp:
            print("  输入不能为空，请重新输入")
            continue
        return resp


def ask_path(question: str, default: str = None) -> str:
    """
    询问文件夹路径，如果路径不存在则询问是否创建
    """
    import os
    
    while True:
        path = ask_input(question, default)
        if not path:
            continue
        
        # 展开 ~
        path = os.path.expanduser(path)
        
        if os.path.exists(path):
            if os.path.isdir(path):
                return path
            else:
                warn(f"路径存在但不是文件夹: {path}")
                continue
        else:
            # 路径不存在，询问是否创建
            if ask(f"文件夹不存在，是否创建？\n    -> {path}"):
                try:
                    os.makedirs(path, exist_ok=True)
                    done(f"已创建: {path}")
                    return path
                except Exception as e:
                    error(f"创建失败: {e}")
                    continue
            else:
                continue
