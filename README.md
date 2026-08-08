# Valorant 每日商店追踪器

追踪无畏契约每日商店刷新记录，支持心愿单匹配、首次出现检测、历史出现查询。

## 功能

- **手动录入**：用户每天手动输入商店刷新的 4 个皮肤
- **心愿单匹配**：自动标记今日商品中哪些在心愿单内
- **首次出现检测**：标记从未出现过的皮肤
- **历史查询**：查询某个皮肤上次出现的日期和出现次数
- **数据持久化**：SQLite 本地数据库存储所有记录

## 快速开始

### 安装依赖

```bash
# 方式一：用 uv（推荐）
uv pip install -r requirements.txt

# 方式二：用 python -m pip
python3.12 -m pip install -r requirements.txt
```

### CLI 使用

```bash
cd E:/Projects/valorant-store-tracker

# 交互模式
python3.12 -m src.main

# 命令行参数模式
python3.12 -m src.main add "781-A协议 幻影" "狂翼掠空 奥丁" "2022全球冠军赛 蝴蝶刀" "RGX 11z Pro//2.0 标配"
python3.12 -m src.main today
python3.12 -m src.main query "蝴蝶刀"
```

### 通过 Telegram 对话操作

直接在 Telegram 中跟 OpenClaw 说：
- "录入今天的商店：XXX XXX XXX XXX"
- "今天商店有什么"
- "查一下蝴蝶刀的历史"
- "把幻影加到心愿单，低于2000VP再买"
- "看看统计"

无需单独的 Bot，通过 OpenClaw Skill 自动映射到 CLI 命令。

## 命令列表

| 命令 | 说明 |
|------|------|
| `add <皮肤1> <皮肤2> <皮肤3> <皮肤4>` | 录入今日商品 |
| `today` | 查看今日商品 |
| `query <皮肤名>` | 查询皮肤历史 |
| `wish add <皮肤名> [备注]` | 添加心愿单 |
| `wish remove <皮肤名>` | 移除心愿单 |
| `wish list` | 查看心愿单 |
| `stats` | 统计概览 |
| `clear <日期>` | 清除某天记录 (YYYY-MM-DD) |
| `export [文件路径]` | 导出数据为 JSON |

## 项目结构

```
valorant-store-tracker/
├── README.md           # 项目说明
├── DESIGN.md           # 详细设计文档
├── requirements.txt    # Python 依赖
├── src/
│   ├── __init__.py
│   ├── main.py         # CLI 入口
│   ├── database.py     # 数据库初始化和操作
│   ├── commands.py     # 命令处理逻辑
│   └── web.py          # Web UI 接口（预留）
├── data/
│   ├── skins.json      # 皮肤数据（zh-CN，整理后）
│   ├── skins_raw.json  # API 原始返回
│   ├── tiers_raw.json  # 皮肤等级数据
│   ├── weapons_raw.json# 武器列表数据
│   └── store.db        # SQLite 数据库（运行时生成）
└── docs/
    └── DESIGN.md
```

OpenClaw Skill 位于 `~/.openclaw/plugin-skills/valorant-store/SKILL.md`

## 数据来源

- **皮肤数据**：[valorant-api.com](https://valorant-api.com) 免费公开 API
- **语言**：简体中文 (zh-CN)，共 1387 个皮肤
- **更新**：每次版本更新后重新从 API 拉取

## 技术栈

- **语言**：Python 3.12+
- **数据库**：SQLite（轻量、零依赖）
- **接口**：CLI + OpenClaw Skill
- **Web**：Flask/FastAPI（待实现）

## 状态

🚧 开发中 — CLI 已实现基础功能，Web UI 预留。
