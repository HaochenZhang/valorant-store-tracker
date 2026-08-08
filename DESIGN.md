# 详细设计文档

## 1. 概述

无畏契约（Valorant）每日商店每天刷新 4 个皮肤/饰品。本工具帮助玩家记录每日刷新情况，追踪心愿单物品的出现频率和规律。

## 2. 设计决策

- **语言**：仅简体中文，使用 `valorant-api.com` 的 `zh-CN` 标准名称，不支持多语言
- **别名**：不支持，用户必须使用标准名称录入（如输入有误则提示）
- **数据源**：`valorant-api.com` 免费公开 API，本地缓存完整皮肤列表
- **商店获取**：不支持自动获取 Riot/腾讯 API，仅由用户每日手动录入
- **接口**：CLI + OpenClaw Skill（通过 Telegram 对话操作），Web UI 预留（接口保留，后续实现）

## 3. 数据模型

### 3.1 皮肤参考表 `skins`（从 API 导入，只读）

| 字段 | 类型 | 说明 |
|------|------|------|
| uuid | TEXT PK | 皮肤 UUID |
| name | TEXT | 皮肤标准名称（简体中文） |
| weapon | TEXT | 武器类型（Vandal/Phantom/Melee 等） |
| tier | TEXT | 皮肤等级（Select/Deluxe/Premium/Ultra/Exclusive） |

### 3.2 每日记录表 `daily_records`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| date | TEXT | 日期 YYYY-MM-DD |
| skin_uuid | TEXT FK | 关联 skins.uuid |
| slot | INTEGER | 商店槽位 1-4 |
| created_at | TEXT | 记录创建时间 ISO-8601 |

**约束**：`UNIQUE(date, skin_uuid)`，同一天同一皮肤只记录一次。

### 3.3 心愿单表 `wishlist`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| skin_uuid | TEXT FK | 关联 skins.uuid |
| note | TEXT | 备注（如心理价位） |
| added_at | TEXT | 加入心愿单日期 |

**约束**：`UNIQUE(skin_uuid)`，同一皮肤只加入一次。

### 3.4 已购入表 `purchased_skins`

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| skin_uuid | TEXT FK | 关联 skins.uuid |
| purchased_at | TEXT | 购入日期 |
| price | INTEGER | 购入价格（VP），可选 |
| note | TEXT | 备注 |

**约束**：`UNIQUE(skin_uuid)`，同一皮肤只记录一次购入。

### 3.5 未知皮肤表 `unknown_skins`（国服独占/API 缺失）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| name | TEXT UNIQUE | 皮肤名称 |
| first_seen | TEXT | 首次出现日期 |
| last_seen | TEXT | 最近出现日期 |
| appear_count | INTEGER | 出现次数 |

当用户录入的皮肤在 `skins` 表中找不到时，自动记录到此表。

## 4. 核心功能

### 4.1 初始化

首次运行时从 `data/skins.json` 导入皮肤数据到 SQLite。

### 4.2 录入今日商品

```
add <皮肤1> <皮肤2> <皮肤3> <皮肤4>
```

流程：
1. 逐个在 `skins` 表中模糊匹配（包含关系）
2. 唯一匹配 → 直接录入
3. 多个匹配 → 列出让用户选择
4. 无匹配 → 记录到 `unknown_skins`，提示用户确认

输出示例：
```
✅ 已录入 2026-08-06 的商品：
  1. 781-A协议 幻影   (Phantom | Ultra)      💖 在心愿单中！
  2. 狂翼掠空 奥丁     (Odin | Deluxe)        ⭐ 首次出现
  3. 蝴蝶刀           (Melee | Exclusive)    📅 上次: 2026-07-15 (22天前)
  4. 标配             (Classic | Standard)   📅 上次: 2026-08-01 (5天前)
```

### 4.3 查看今日商品

```
today
```

显示今日已录入的商品，附带心愿单标记和历史信息。

### 4.4 心愿单管理

```
wish add <皮肤名> [备注]
wish remove <皮肤名>
wish list
```

### 4.5 历史查询

```
query <皮肤名>
```

输出示例：
```
🔍 蝴蝶刀
  武器：近战武器
  等级：Exclusive
  首次出现：2026-06-01
  最近出现：2026-08-06
  总出现次数：7
  出现日期：06-01, 06-15, 07-02, 07-18, 07-30, 08-03, 08-06
  💖 在心愿单中
  ✅ 已购入 (2026-07-20)
```

### 4.6 购入管理

```
purchase add <皮肤名> [价格VP] [备注]   # 标记已购入
purchase remove <皮肤名>                # 取消购入标记
purchase list                           # 查看已购入列表
```

录入今日商品时，已购入的皮肤会显示 ✅ 标记。
查询皮肤历史时，也会显示是否已购入。

### 4.7 统计概览

```
stats
```

输出：
```
📊 数据库统计
  总记录天数：45天
  已录入皮肤：128种
  心愿单商品：5件
  已购入商品：12件
  最常出现：标配 (15次)
  最久未见：龙狙 (上次: 2026-05-20, 78天前)
```

### 4.8 导入导出

```
export [文件路径]     # 导出为 JSON
import <文件路径>     # 从 JSON 导入
```

## 5. 接口设计

### 5.1 CLI（命令行）

直接运行 Python 脚本，交互式或命令行参数。

### 5.2 OpenClaw Skill（Telegram 对话）

通过 OpenClaw Skill 将用户自然语言映射到 CLI 命令。用户在 Telegram 中直接与 OpenClaw 对话即可操作：

- "录入今天的商店：XXX XXX XXX XXX" → `add`
- "今天商店有什么" → `today`
- "查一下蝴蝶刀" → `query`
- "把幻影加到心愿单" → `wish add`
- "统计数据" → `stats`

Skill 文件位于 `~/.openclaw/plugin-skills/valorant-store/SKILL.md`

### 5.3 Web UI（预留）

Flask/FastAPI Web 界面，后续实现。接口与 CLI 保持一致。

### 5.4 导入导出

- JSON 格式导出所有数据（每日记录 + 心愿单）
- 从 JSON 导入，用于数据迁移或备份

## 6. 目录结构

```
valorant-store-tracker/
├── README.md
├── DESIGN.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── main.py           # CLI 入口
│   ├── database.py       # 数据库初始化和操作
│   ├── commands.py       # 命令处理逻辑
│   └── web.py            # Web UI 接口（预留）
├── data/
│   ├── skins.json        # API 皮肤数据（zh-CN，整理后）
│   ├── skins_raw.json    # API 原始返回
│   ├── tiers_raw.json    # 皮肤等级数据
│   ├── weapons_raw.json  # 武器列表数据
│   └── store.db          # SQLite 数据库（运行时生成）
└── docs/
    └── DESIGN.md
```
