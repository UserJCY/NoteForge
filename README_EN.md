# NoteForge

Parse Chinese essay review PPTs (.pptx), extract text & images, and generate structured Markdown notes via AI — for students to print and review.

## Features

- Parse PPTX files, extract text and embedded images
- AI image recognition (essay screenshots, annotations, etc.)
- Auto-generate structured notes with 7 sections
- Incremental processing — only new PPTs each run
- Digest AI merge — deduplicate, categorize and refine across multiple notes
- Reprocess single or all PPTs

## Requirements

Python 3.10+

```bash
pip install python-pptx Pillow requests
```

## Setup

```bash
python setup.py
```

Follow the prompts:
1. Select model (default `qwen3.5-plus`)
2. Enter Alibaba Bailian API Key
3. Set PPT source folder
4. Set notes output folder
5. Set digest name (default "作文讲评")

## Daily Use

```bash
python run.py
```

Scans PPT folder → lists new files → confirms → processes one by one → updates digest.

### Commands

| Command | What it does |
|---------|-------------|
| `python run.py` | Scan & process new PPTs |
| `python run.py --status` | Show stats only, no processing |
| `python run.py --reprocess 文件名.pptx` | Reprocess one PPT |
| `python run.py --reprocess all` | Reprocess all |
| `python setup.py --config` | Modify config |

## Note Structure

Each PPT produces one note with 7 sections:

1. **核心概念与定义** — Core concepts, definitions, boundaries
2. **论证角度与方法** — Argumentation angles, methods, sentence templates
3. **写作技巧** — Writing techniques, paragraph patterns, openings/closings
4. **常见问题与避坑** — Common mistakes, traps, pitfalls
5. **本节课要点总结** — Key takeaways (2-3 points)
6. **素材积累** — Vocabulary, quotes, examples *(not in digest)*
7. **专项写作指导** — Task-specific writing guidance *(not in digest)*

The digest (total note) AI-merges sections 1–5 across all notes, keeping only general writing skills that work for any essay task.

## Project Structure

```
NoteForge/
├── setup.py                # First-time setup
├── run.py                  # Daily operation
├── config.json             # Auto-generated config
├── processed.json          # Processing records
├── lib/
│   ├── ui.py               # Terminal UI
│   ├── config_manager.py   # Config read/write
│   ├── ppt_parser.py       # PPT parsing
│   ├── ai_processor.py     # AI API calls
│   ├── note_generator.py   # Single note output
│   └── digest_generator.py # Digest generation
├── tmp/                    # Temp files
├── README_EN.md
└── README_ZH.md
```

## Tips

- Get your API Key at [Alibaba Bailian Console](https://bailian.console.aliyun.com/)
- Recommended models: `qwen3.5-plus` (vision), `qwen-plus` (text)
- Press Enter to accept defaults
- To share: copy the folder, run `pip install python-pptx Pillow requests`
