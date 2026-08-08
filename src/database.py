"""数据库初始化和操作"""

import sqlite3
import os
import sys
import json
from datetime import date, datetime
from typing import Optional

# 修复 Windows 控制台编码问题
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "store.db")
SKINS_JSON = os.path.join(DB_DIR, "skins.json")


def get_connection() -> sqlite3.Connection:
    """获取数据库连接"""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """初始化数据库表结构"""
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS skins (
            uuid TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            weapon TEXT NOT NULL,
            tier TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS daily_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            skin_uuid TEXT NOT NULL,
            slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND 4),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (skin_uuid) REFERENCES skins(uuid),
            UNIQUE(date, skin_uuid)
        );

        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skin_uuid TEXT NOT NULL UNIQUE,
            note TEXT,
            added_at TEXT NOT NULL DEFAULT (date('now')),
            FOREIGN KEY (skin_uuid) REFERENCES skins(uuid)
        );

        CREATE TABLE IF NOT EXISTS purchased_skins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skin_uuid TEXT NOT NULL UNIQUE,
            purchased_at TEXT NOT NULL,
            price INTEGER,
            note TEXT,
            FOREIGN KEY (skin_uuid) REFERENCES skins(uuid)
        );

        CREATE TABLE IF NOT EXISTS unknown_skins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            appear_count INTEGER NOT NULL DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_daily_date ON daily_records(date);
        CREATE INDEX IF NOT EXISTS idx_daily_skin ON daily_records(skin_uuid);
        CREATE INDEX IF NOT EXISTS idx_wishlist_skin ON wishlist(skin_uuid);
    """)

    conn.commit()
    conn.close()


def load_skins_from_json() -> None:
    """从 skins.json 导入皮肤数据到数据库（仅首次）"""
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM skins").fetchone()[0]
    if count > 0:
        conn.close()
        return

    with open(SKINS_JSON, "r", encoding="utf-8") as f:
        skins = json.load(f)

    conn.executemany(
        "INSERT OR IGNORE INTO skins (uuid, name, weapon, tier) VALUES (?, ?, ?, ?)",
        [(s["uuid"], s["name"], s["weapon"], s["tier"]) for s in skins],
    )
    conn.commit()
    conn.close()
    print(f"✅ 已导入 {len(skins)} 个皮肤数据")


def search_skin(keyword: str) -> list[dict]:
    """模糊搜索皮肤，返回匹配列表"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT uuid, name, weapon, tier FROM skins WHERE name LIKE ? ORDER BY name",
        (f"%{keyword}%",),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_skin_by_uuid(uuid: str) -> Optional[dict]:
    """根据 UUID 获取皮肤"""
    conn = get_connection()
    row = conn.execute(
        "SELECT uuid, name, weapon, tier FROM skins WHERE uuid = ?", (uuid,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_daily_record(date_str: str, skin_uuid: str, slot: int) -> None:
    """添加每日记录"""
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO daily_records (date, skin_uuid, slot) VALUES (?, ?, ?)",
        (date_str, skin_uuid, slot),
    )
    conn.commit()
    conn.close()


def get_daily_records(date_str: str) -> list[dict]:
    """获取某天的记录"""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT dr.slot, dr.skin_uuid, s.name, s.weapon, s.tier
        FROM daily_records dr
        JOIN skins s ON dr.skin_uuid = s.uuid
        WHERE dr.date = ?
        ORDER BY dr.slot
        """,
        (date_str,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_skin_history(skin_uuid: str) -> list[str]:
    """获取某皮肤的所有出现日期"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT date FROM daily_records WHERE skin_uuid = ? ORDER BY date",
        (skin_uuid,),
    ).fetchall()
    conn.close()
    return [r["date"] for r in rows]


def get_last_seen(skin_uuid: str, before_date: str) -> Optional[str]:
    """获取某皮肤在指定日期之前的最近一次出现"""
    conn = get_connection()
    row = conn.execute(
        "SELECT MAX(date) as last FROM daily_records WHERE skin_uuid = ? AND date < ?",
        (skin_uuid, before_date),
    ).fetchone()
    conn.close()
    return row["last"] if row and row["last"] else None


def is_in_wishlist(skin_uuid: str) -> bool:
    """检查是否在心愿单中"""
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM wishlist WHERE skin_uuid = ?", (skin_uuid,)
    ).fetchone()
    conn.close()
    return row is not None


def get_wishlist() -> list[dict]:
    """获取心愿单"""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT w.skin_uuid, s.name, s.weapon, s.tier, w.note, w.added_at
        FROM wishlist w
        JOIN skins s ON w.skin_uuid = s.uuid
        ORDER BY w.added_at
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_to_wishlist(skin_uuid: str, note: str = None) -> bool:
    """添加到心愿单，返回是否成功"""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO wishlist (skin_uuid, note) VALUES (?, ?)",
            (skin_uuid, note),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def remove_from_wishlist(skin_uuid: str) -> bool:
    """从心愿单移除，返回是否成功"""
    conn = get_connection()
    cur = conn.execute("DELETE FROM wishlist WHERE skin_uuid = ?", (skin_uuid,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


# --- 已购入 ---

def is_purchased(skin_uuid: str) -> Optional[dict]:
    """检查是否已购入，返回购入信息或 None"""
    conn = get_connection()
    row = conn.execute(
        "SELECT purchased_at, price, note FROM purchased_skins WHERE skin_uuid = ?",
        (skin_uuid,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_purchase(skin_uuid: str, purchased_at: str, price: int = None, note: str = None) -> bool:
    """标记已购入，返回是否成功"""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO purchased_skins (skin_uuid, purchased_at, price, note) VALUES (?, ?, ?, ?)",
            (skin_uuid, purchased_at, price, note),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def remove_purchase(skin_uuid: str) -> bool:
    """取消购入标记，返回是否成功"""
    conn = get_connection()
    cur = conn.execute("DELETE FROM purchased_skins WHERE skin_uuid = ?", (skin_uuid,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def get_purchased_skins() -> list[dict]:
    """获取已购入列表"""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT ps.skin_uuid, s.name, s.weapon, s.tier, ps.purchased_at, ps.price, ps.note
        FROM purchased_skins ps
        JOIN skins s ON ps.skin_uuid = s.uuid
        ORDER BY ps.purchased_at DESC
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- unknown skins (国服独占/API 缺失) ---

def add_unknown_skin(name: str, date_str: str) -> None:
    """记录未知皮肤"""
    conn = get_connection()
    existing = conn.execute(
        "SELECT id, appear_count FROM unknown_skins WHERE name = ?", (name,)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE unknown_skins SET last_seen = ?, appear_count = appear_count + 1 WHERE id = ?",
            (date_str, existing["id"]),
        )
    else:
        conn.execute(
            "INSERT INTO unknown_skins (name, first_seen, last_seen, appear_count) VALUES (?, ?, ?, 1)",
            (name, date_str, date_str),
        )
    conn.commit()
    conn.close()


def search_unknown_skin(name: str) -> Optional[dict]:
    """搜索未知皮肤"""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM unknown_skins WHERE name = ?", (name,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# --- 统计 ---

def get_stats() -> dict:
    """获取统计数据"""
    conn = get_connection()

    total_days = conn.execute(
        "SELECT COUNT(DISTINCT date) FROM daily_records"
    ).fetchone()[0]

    total_skins = conn.execute(
        "SELECT COUNT(DISTINCT skin_uuid) FROM daily_records"
    ).fetchone()[0]

    wishlist_count = conn.execute("SELECT COUNT(*) FROM wishlist").fetchone()[0]

    purchased_count = conn.execute("SELECT COUNT(*) FROM purchased_skins").fetchone()[0]

    most_common = conn.execute(
        """
        SELECT s.name, COUNT(*) as cnt
        FROM daily_records dr JOIN skins s ON dr.skin_uuid = s.uuid
        GROUP BY dr.skin_uuid ORDER BY cnt DESC LIMIT 1
        """
    ).fetchone()

    longest_absent = conn.execute(
        """
        SELECT s.name, MAX(dr.date) as last_date
        FROM daily_records dr JOIN skins s ON dr.skin_uuid = s.uuid
        GROUP BY dr.skin_uuid
        ORDER BY last_date ASC LIMIT 1
        """
    ).fetchone()

    conn.close()

    return {
        "total_days": total_days,
        "total_skins": total_skins,
        "wishlist_count": wishlist_count,
        "purchased_count": purchased_count,
        "most_common": dict(most_common) if most_common else None,
        "longest_absent": dict(longest_absent) if longest_absent else None,
    }
