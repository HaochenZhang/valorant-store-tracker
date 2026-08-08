"""CLI 入口"""

import sys
import os
import shlex

# 修复 Windows 控制台编码问题
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

from . import database as db
from . import commands


def parse_and_run(args: list[str]) -> str:
    """解析命令并执行"""
    if not args:
        return commands.cmd_help()

    cmd = args[0].lower()
    rest = args[1:]

    if cmd == "add":
        # 支持可选日期参数: add [YYYY-MM-DD] <skin1> <skin2> <skin3> <skin4>
        date_override = None
        if len(rest) >= 5 and len(rest[0]) == 10 and rest[0][4] == "-" and rest[0][7] == "-":
            date_override = rest[0]
            rest = rest[1:]
        return commands.cmd_add(rest, date_override)
    elif cmd == "today":
        return commands.cmd_today()
    elif cmd == "query":
        if not rest:
            return "❌ 用法: query <皮肤名>"
        return commands.cmd_query(" ".join(rest))
    elif cmd == "wish":
        if not rest:
            return commands.cmd_wish("list", [])
        action = rest[0].lower()
        return commands.cmd_wish(action, rest[1:])
    elif cmd == "purchase":
        if not rest:
            return commands.cmd_purchase("list", [])
        action = rest[0].lower()
        return commands.cmd_purchase(action, rest[1:])
    elif cmd == "stats":
        return commands.cmd_stats()
    elif cmd == "clear":
        if not rest:
            return "❌ 用法: clear <日期 YYYY-MM-DD>"
        return commands.cmd_clear(rest[0])
    elif cmd == "export":
        return commands.cmd_export(rest[0] if rest else None)
    elif cmd in ("help", "?"):
        return commands.cmd_help()
    else:
        return f"❌ 未知命令: {cmd}\n输入 `help` 查看可用命令。"


def main():
    """主入口"""
    db.init_db()
    db.load_skins_from_json()

    if len(sys.argv) > 1:
        # 命令行参数模式
        result = parse_and_run(sys.argv[1:])
        print(result)
    else:
        # 交互模式
        print("🎮 Valorant 每日商店追踪器")
        print("输入 help 查看可用命令，输入 quit 退出。\n")

        while True:
            try:
                line = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n👋 再见！")
                break

            if not line:
                continue
            if line.lower() in ("quit", "exit", "q"):
                print("👋 再见！")
                break

            try:
                parts = shlex.split(line)
            except ValueError:
                parts = line.split()
            result = parse_and_run(parts)
            print(result)
            print()


if __name__ == "__main__":
    main()
