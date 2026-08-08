"""命令处理逻辑"""

from datetime import date, datetime
from typing import Optional
from . import database as db


def resolve_skin(keyword: str, interactive: bool = False) -> dict:
    """
    解析用户输入的皮肤名。
    返回: {"status": "ok", "skin": {...}}
           {"status": "ambiguous", "matches": [...]}
           {"status": "not_found", "name": "..."}
    """
    results = db.search_skin(keyword)
    if len(results) == 1:
        return {"status": "ok", "skin": results[0]}
    elif len(results) > 1:
        # 优先精确匹配
        exact = [r for r in results if r["name"] == keyword]
        if len(exact) == 1:
            return {"status": "ok", "skin": exact[0]}
        # 优先以关键词开头的匹配
        starts_with = [r for r in results if r["name"].startswith(keyword)]
        if len(starts_with) == 1:
            return {"status": "ok", "skin": starts_with[0]}
        if interactive and len(results) <= 15:
            return {"status": "pick", "matches": results}
        return {"status": "ambiguous", "matches": results}
    else:
        return {"status": "not_found", "name": keyword}


def pick_from_matches(matches: list[dict]) -> dict:
    """交互式选择皮肤"""
    print("\n🔍 多个匹配，请选择：")
    for i, m in enumerate(matches, 1):
        print(f"  {i}. {m['name']} ({m['weapon']} | {m['tier']})")
    while True:
        try:
            choice = input("输入编号 (0 取消): ").strip()
            if choice == "0":
                return None
            idx = int(choice) - 1
            if 0 <= idx < len(matches):
                return matches[idx]
            print(f"❌ 请输入 1-{len(matches)} 之间的数字")
        except (ValueError, EOFError):
            print("❌ 请输入数字")


def cmd_add(names: list[str], date_str: Optional[str] = None) -> str:
    """录入今日商品（4个）"""
    if len(names) != 4:
        return "❌ 请输入恰好 4 个皮肤名称，用空格分隔。\n用法: add <皮肤1> <皮肤2> <皮肤3> <皮肤4>"

    today = date_str or date.today().isoformat()

    # 检查今天是否已录入
    existing = db.get_daily_records(today)
    if existing:
        return f"⚠️ {today} 已录入过商品，如需覆盖请先用 `clear {today}` 清除。"

    lines = [f"✅ 已录入 {today} 的商品："]
    resolved = []

    for i, name in enumerate(names, 1):
        result = resolve_skin(name, interactive=True)
        if result["status"] == "ok":
            resolved.append(result["skin"])
        elif result["status"] == "pick":
            picked = pick_from_matches(result["matches"])
            if picked:
                resolved.append(picked)
            else:
                resolved.append(None)
                lines.append(f"  {i}. ⏭️ 已跳过")
        elif result["status"] == "ambiguous":
            matches = result["matches"]
            match_list = "\n".join(f"  - {m['name']} ({m['weapon']})" for m in matches[:10])
            return f"❌ 第{i}个皮肤「{name}」有多个匹配，请更精确地输入：\n{match_list}"
        else:
            # 未找到，记录为未知皮肤
            db.add_unknown_skin(name, today)
            resolved.append(None)
            lines.append(f"  {i}. ❓ {name} — 未在数据库中找到，已记录")

    for i, skin in enumerate(resolved, 1):
        if skin is None:
            continue

        # 写入记录
        db.add_daily_record(today, skin["uuid"], i)

        # 构建状态标记
        tags = []
        tags.append(f"{skin['weapon']} | {skin['tier']}")

        if db.is_in_wishlist(skin["uuid"]):
            tags.append("💖 在心愿单中")
        else:
            history = db.get_skin_history(skin["uuid"])
            if len(history) <= 1:
                tags.append("⭐ 首次出现")
            else:
                last = db.get_last_seen(skin["uuid"], today)
                if last:
                    d1 = datetime.strptime(last, "%Y-%m-%d")
                    d2 = datetime.strptime(today, "%Y-%m-%d")
                    days_ago = (d2 - d1).days
                    tags.append(f"📅 上次: {last} ({days_ago}天前)")

        purchased = db.is_purchased(skin["uuid"])
        if purchased:
            tags.append(f"✅ 已购入 ({purchased['purchased_at']})")

        lines.append(f"  {i}. {skin['name']}   ({' | '.join(tags)})")

    return "\n".join(lines)


def cmd_today(date_str: Optional[str] = None) -> str:
    """查看今日商品"""
    today = date_str or date.today().isoformat()
    records = db.get_daily_records(today)

    if not records:
        return f"📭 {today} 尚未录入商品。使用 `add` 命令录入。"

    lines = [f"🛒 {today} 商店商品："]
    for r in records:
        tags = [f"{r['weapon']} | {r['tier']}"]
        if db.is_in_wishlist(r["skin_uuid"]):
            tags.append("💖 心愿单")
        purchased = db.is_purchased(r["skin_uuid"])
        if purchased:
            tags.append(f"✅ 已购入")
        lines.append(f"  {r['slot']}. {r['name']}   ({' | '.join(tags)})")

    return "\n".join(lines)


def cmd_query(keyword: str, date_str: Optional[str] = None) -> str:
    """查询皮肤历史"""
    result = resolve_skin(keyword, interactive=True)
    if result["status"] == "pick":
        picked = pick_from_matches(result["matches"])
        if not picked:
            return "⏭️ 已取消"
        result = {"status": "ok", "skin": picked}
    if result["status"] == "ambiguous":
        matches = result["matches"]
        match_list = "\n".join(f"  - {m['name']} ({m['weapon']})" for m in matches[:10])
        return f"🔍 「{keyword}」有多个匹配，请更精确地输入：\n{match_list}"
    elif result["status"] == "not_found":
        # 检查未知皮肤表
        unknown = db.search_unknown_skin(keyword)
        if unknown:
            lines = [
                f"🔍 {unknown['name']}（未知皮肤，未在官方数据库中）",
                f"  首次出现：{unknown['first_seen']}",
                f"  最近出现：{unknown['last_seen']}",
                f"  总出现次数：{unknown['appear_count']}",
            ]
            return "\n".join(lines)
        return f"❌ 未找到皮肤「{keyword}」。"

    skin = result["skin"]
    history = db.get_skin_history(skin["uuid"])
    in_wishlist = db.is_in_wishlist(skin["uuid"])

    lines = [
        f"🔍 {skin['name']}",
        f"  武器：{skin['weapon']}",
        f"  等级：{skin['tier']}",
    ]

    if history:
        lines.append(f"  首次出现：{history[0]}")
        lines.append(f"  最近出现：{history[-1]}")
        lines.append(f"  总出现次数：{len(history)}")
        # 最多显示最近10次
        recent = history[-10:]
        dates_str = ", ".join(d[5:] for d in recent)  # 去掉年份
        if len(history) > 10:
            dates_str = f"...{dates_str}"
        lines.append(f"  出现日期：{dates_str}")
    else:
        lines.append("  📭 尚未在商店中出现过")

    if in_wishlist:
        lines.append("  💖 在心愿单中")

    purchased = db.is_purchased(skin["uuid"])
    if purchased:
        price_str = f", {purchased['price']}VP" if purchased['price'] else ""
        note_str = f" — {purchased['note']}" if purchased['note'] else ""
        lines.append(f"  ✅ 已购入 ({purchased['purchased_at']}{price_str}){note_str}")

    return "\n".join(lines)


def cmd_wish(action: str, args: list[str]) -> str:
    """心愿单管理"""
    if action == "list":
        wishlist = db.get_wishlist()
        if not wishlist:
            return "📭 心愿单为空。使用 `wish add <皮肤名>` 添加。"
        lines = ["💖 心愿单："]
        for w in wishlist:
            note = f" — {w['note']}" if w["note"] else ""
            lines.append(f"  - {w['name']} ({w['weapon']}){note}")
        return "\n".join(lines)

    elif action == "add":
        if not args:
            return "❌ 用法: wish add <皮肤名> [备注]"
        keyword = args[0]
        note = " ".join(args[1:]) if len(args) > 1 else None

        result = resolve_skin(keyword, interactive=True)
        if result["status"] == "pick":
            picked = pick_from_matches(result["matches"])
            if not picked:
                return "⏭️ 已取消"
            result = {"status": "ok", "skin": picked}
        if result["status"] == "ambiguous":
            matches = result["matches"]
            match_list = "\n".join(f"  - {m['name']} ({m['weapon']})" for m in matches[:10])
            return f"❌ 「{keyword}」有多个匹配：\n{match_list}"
        elif result["status"] == "not_found":
            return f"❌ 未找到皮肤「{keyword}」。"

        skin = result["skin"]
        if db.add_to_wishlist(skin["uuid"], note):
            return f"💖 已添加到心愿单：{skin['name']} ({skin['weapon']})"
        else:
            return f"⚠️ {skin['name']} 已在心愿单中。"

    elif action == "remove":
        if not args:
            return "❌ 用法: wish remove <皮肤名>"
        keyword = args[0]

        result = resolve_skin(keyword, interactive=True)
        if result["status"] == "pick":
            picked = pick_from_matches(result["matches"])
            if not picked:
                return "⏭️ 已取消"
            result = {"status": "ok", "skin": picked}
        if result["status"] != "ok":
            return f"❌ 未找到皮肤「{keyword}」。"

        skin = result["skin"]
        if db.remove_from_wishlist(skin["uuid"]):
            return f"🗑️ 已从心愿单移除：{skin['name']}"
        else:
            return f"⚠️ {skin['name']} 不在心愿单中。"

    else:
        return "❌ 用法: wish <add|remove|list> [皮肤名] [备注]"


def cmd_purchase(action: str, args: list[str]) -> str:
    """购入管理"""
    today = date.today().isoformat()

    if action == "list":
        purchased = db.get_purchased_skins()
        if not purchased:
            return "📭 暂无已购入记录。使用 `purchase add <皮肤名>` 添加。"
        lines = ["✅ 已购入列表："]
        for p in purchased:
            price_str = f" {p['price']}VP" if p['price'] else ""
            note_str = f" — {p['note']}" if p['note'] else ""
            lines.append(f"  - {p['name']} ({p['weapon']}){price_str} ({p['purchased_at']}){note_str}")
        return "\n".join(lines)

    elif action == "add":
        if not args:
            return "❌ 用法: purchase add <皮肤名> [价格VP] [备注]"
        keyword = args[0]

        # 解析可选的价格和备注
        price = None
        note = None
        if len(args) > 1:
            for a in args[1:]:
                if a.upper().endswith("VP") and a[:-2].isdigit():
                    price = int(a[:-2])
                else:
                    note = a

        result = resolve_skin(keyword, interactive=True)
        if result["status"] == "pick":
            picked = pick_from_matches(result["matches"])
            if not picked:
                return "⏭️ 已取消"
            result = {"status": "ok", "skin": picked}
        if result["status"] == "ambiguous":
            matches = result["matches"]
            match_list = "\n".join(f"  - {m['name']} ({m['weapon']})" for m in matches[:10])
            return f"❌ 「{keyword}」有多个匹配：\n{match_list}"
        elif result["status"] == "not_found":
            return f"❌ 未找到皮肤「{keyword}」。"

        skin = result["skin"]
        if db.add_purchase(skin["uuid"], today, price, note):
            price_str = f" {price}VP" if price else ""
            return f"✅ 已标记购入：{skin['name']} ({skin['weapon']}){price_str}"
        else:
            return f"⚠️ {skin['name']} 已标记过购入。"

    elif action == "remove":
        if not args:
            return "❌ 用法: purchase remove <皮肤名>"
        keyword = args[0]

        result = resolve_skin(keyword, interactive=True)
        if result["status"] == "pick":
            picked = pick_from_matches(result["matches"])
            if not picked:
                return "⏭️ 已取消"
            result = {"status": "ok", "skin": picked}
        if result["status"] != "ok":
            return f"❌ 未找到皮肤「{keyword}」。"

        skin = result["skin"]
        if db.remove_purchase(skin["uuid"]):
            return f"🗑️ 已取消购入标记：{skin['name']}"
        else:
            return f"⚠️ {skin['name']} 未标记过购入。"

    else:
        return "❌ 用法: purchase <add|remove|list> [皮肤名] [价格] [备注]"


def cmd_stats() -> str:
    """统计概览"""
    stats = db.get_stats()

    lines = [
        "📊 数据库统计",
        f"  总记录天数：{stats['total_days']}天",
        f"  已录入皮肤：{stats['total_skins']}种",
        f"  心愿单商品：{stats['wishlist_count']}件",
        f"  已购入商品：{stats['purchased_count']}件",
    ]

    if stats["most_common"]:
        mc = stats["most_common"]
        lines.append(f"  最常出现：{mc['name']} ({mc['cnt']}次)")

    if stats["longest_absent"]:
        la = stats["longest_absent"]
        d1 = datetime.strptime(la["last_date"], "%Y-%m-%d")
        d2 = datetime.now()
        days = (d2 - d1).days
        lines.append(f"  最久未见：{la['name']} (上次: {la['last_date']}, {days}天前)")

    return "\n".join(lines)


def cmd_clear(date_str: str) -> str:
    """清除某天的记录"""
    conn = db.get_connection()
    cur = conn.execute("DELETE FROM daily_records WHERE date = ?", (date_str,))
    conn.commit()
    deleted = cur.rowcount
    conn.close()
    if deleted:
        return f"🗑️ 已清除 {date_str} 的 {deleted} 条记录。"
    else:
        return f"📭 {date_str} 没有记录。"


def cmd_export(filepath: Optional[str] = None) -> str:
    """导出数据为 JSON"""
    import json

    filepath = filepath or f"export_{date.today().isoformat()}.json"
    conn = db.get_connection()

    records = conn.execute(
        """
        SELECT dr.date, dr.slot, s.name, s.weapon, s.tier
        FROM daily_records dr JOIN skins s ON dr.skin_uuid = s.uuid
        ORDER BY dr.date DESC, dr.slot
        """
    ).fetchall()

    wishlist = conn.execute(
        """
        SELECT s.name, w.note, w.added_at
        FROM wishlist w JOIN skins s ON w.skin_uuid = s.uuid
        """
    ).fetchall()

    conn.close()

    data = {
        "exported_at": datetime.now().isoformat(),
        "records": [dict(r) for r in records],
        "wishlist": [dict(w) for w in wishlist],
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return f"📦 已导出到 {filepath}（{len(records)} 条记录，{len(wishlist)} 个心愿单）"


def cmd_help() -> str:
    """帮助信息"""
    return """
🎮 Valorant 每日商店追踪器

命令：
  add <皮肤1> <皮肤2> <皮肤3> <皮肤4>  录入今日商品
  today                                  查看今日商品
  query <皮肤名>                         查询皮肤历史
  wish add <皮肤名> [备注]               添加心愿单
  wish remove <皮肤名>                   移除心愿单
  wish list                              查看心愿单
  purchase add <皮肤名> [价格VP] [备注]  标记已购入
  purchase remove <皮肤名>               取消购入标记
  purchase list                          查看已购入列表
  stats                                  统计概览
  clear <日期>                           清除某天记录 (YYYY-MM-DD)
  export [文件路径]                       导出数据为 JSON
  help                                   显示此帮助
""".strip()
