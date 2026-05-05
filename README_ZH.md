# NoteForge

自动解析语文作文评讲 PPT（.pptx），提取文字和图片，调用 AI 整理成结构化 Markdown 笔记，方便打印复习。

## 功能

- 解析 PPTX 文件，提取文本和嵌入图片
- AI 识别图片内容（作文截图、批注等）
- 自动生成带 7 个栏目的结构化笔记
- 增量处理：每次只处理新 PPT，已处理的不重复跑
- 总笔记 AI 合并：多篇笔记自动去重、归类、提炼为通用写作技巧
- 支持重新处理单个或全部 PPT

## 环境要求

Python 3.10+

```bash
pip install python-pptx Pillow requests
```

## 首次使用

```bash
python setup.py
```

按提示输入：
1. 选择模型（默认 `qwen3.5-plus`）
2. 输入阿里百炼 API Key
3. 设置 PPT 源文件夹路径
4. 设置笔记输出文件夹路径
5. 设置总笔记文件名（默认"作文讲评"）

## 日常使用

```bash
python run.py
```

自动扫描 PPT 文件夹 → 列出新文件 → 确认 → 逐个处理 → 更新总笔记。

### 命令一览

| 命令 | 作用 |
|------|------|
| `python run.py` | 扫描并处理新 PPT |
| `python run.py --status` | 只看统计，不处理 |
| `python run.py --reprocess 文件名.pptx` | 重新处理指定 PPT |
| `python run.py --reprocess all` | 全部重跑 |
| `python setup.py --config` | 修改已有配置 |

## 笔记结构

每份 PPT 生成一篇笔记，包含 7 个栏目：

1. **核心概念与定义** — 关键词界定、内涵与外延
2. **论证角度与方法** — 论证维度、方法示例、句式模板
3. **写作技巧** — 段落范式、逻辑词、开头/结尾写法
4. **常见问题与避坑** — 概念偷换、偏题、论据误区
5. **本节课要点总结** — 最核心的 2-3 个要点
6. **素材积累** — 好词好句与论据素材（不收入总笔记）
7. **专项写作指导** — 针对本次作文题目的具体建议（不收入总笔记）

总笔记将前 5 个栏目用 AI 合并提炼，只保留适用于各类写作的通用技能。

## 文件结构

```
NoteForge/
├── setup.py                # 首次配置
├── run.py                  # 日常运行
├── config.json             # 配置（运行 setup 后生成）
├── processed.json          # 已处理文件记录
├── lib/
│   ├── ui.py               # 终端交互
│   ├── config_manager.py   # 配置读写
│   ├── ppt_parser.py       # PPT 解析
│   ├── ai_processor.py     # AI API 调用
│   ├── note_generator.py   # 单篇笔记输出
│   └── digest_generator.py # 总笔记生成
├── tmp/                    # 临时文件
├── README_EN.md
└── README_ZH.md
```

## 提示

- 需要先在[百炼控制台](https://bailian.console.aliyun.com/)获取 API Key
- 推荐模型组合：`qwen3.5-plus`（图片识别）+ `qwen-plus`（文本整理）
- 所有确认直接回车即可（默认 Y）
- 分享给同学：复制整个文件夹，运行 `pip install python-pptx Pillow requests` 安装依赖
