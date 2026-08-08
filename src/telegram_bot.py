"""Telegram Bot 接口"""

import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from . import database as db
from . import commands

logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """启动命令"""
    await update.message.reply_text(
        "🎮 Valorant 每日商店追踪器\n"
        "输入 /help 查看可用命令。"
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """帮助命令"""
    text = (
        "🎮 Valorant 每日商店追踪器\n\n"
        "命令：\n"
        "/add <皮肤1> <皮肤2> <皮肤3> <皮肤4> — 录入今日商品\n"
        "/today — 查看今日商品\n"
        "/query <皮肤名> — 查询皮肤历史\n"
        "/wish add <皮肤名> [备注] — 添加心愿单\n"
        "/wish remove <皮肤名> — 移除心愿单\n"
        "/wish list — 查看心愿单\n"
        "/stats — 统计概览\n"
        "/clear <日期> — 清除某天记录\n"
        "/export — 导出数据"
    )
    await update.message.reply_text(text)


async def cmd_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """录入今日商品"""
    if not context.args or len(context.args) != 4:
        await update.message.reply_text("❌ 用法: /add <皮肤1> <皮肤2> <皮肤3> <皮肤4>")
        return
    result = commands.cmd_add(context.args)
    await update.message.reply_text(result)


async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """查看今日商品"""
    result = commands.cmd_today()
    await update.message.reply_text(result)


async def cmd_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """查询皮肤历史"""
    if not context.args:
        await update.message.reply_text("❌ 用法: /query <皮肤名>")
        return
    keyword = " ".join(context.args)
    result = commands.cmd_query(keyword)
    await update.message.reply_text(result)


async def cmd_wish(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """心愿单管理"""
    if not context.args:
        result = commands.cmd_wish("list", [])
        await update.message.reply_text(result)
        return

    action = context.args[0].lower()
    args = context.args[1:]
    result = commands.cmd_wish(action, args)
    await update.message.reply_text(result)


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """统计概览"""
    result = commands.cmd_stats()
    await update.message.reply_text(result)


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """清除某天记录"""
    if not context.args:
        await update.message.reply_text("❌ 用法: /clear <日期 YYYY-MM-DD>")
        return
    result = commands.cmd_clear(context.args[0])
    await update.message.reply_text(result)


async def cmd_export(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """导出数据"""
    filepath = context.args[0] if context.args else None
    result = commands.cmd_export(filepath)
    await update.message.reply_text(result)


def main():
    """启动 Bot"""
    if not BOT_TOKEN:
        print("❌ 请设置环境变量 TELEGRAM_BOT_TOKEN")
        return

    db.init_db()
    db.load_skins_from_json()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("add", cmd_add))
    app.add_handler(CommandHandler("today", cmd_today))
    app.add_handler(CommandHandler("query", cmd_query))
    app.add_handler(CommandHandler("wish", cmd_wish))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(CommandHandler("export", cmd_export))

    print("🤖 Telegram Bot 已启动...")
    app.run_polling()


if __name__ == "__main__":
    main()
