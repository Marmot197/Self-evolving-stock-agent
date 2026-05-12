"""Telegram bot service for periodic stock report delivery."""
from __future__ import annotations

import asyncio
from telegram import Bot
from telegram.error import TelegramError

from src.config import settings


def _bot() -> Bot:
    return Bot(token=settings.telegram_bot_token)


async def send_report(chat_id: str, tickers: list[str], analyses: list[dict]) -> bool:
    """Send a formatted stock analysis report to a Telegram chat."""
    lines = ["📊 *자가진화 AI 주식 분석 리포트*\n"]
    for a in analyses:
        direction_emoji = {"UP": "📈", "DOWN": "📉", "SIDEWAYS": "↔️"}.get(
            a.get("prediction", ""), "❓")
        lines.append(
            f"*{a.get('ticker', '')}* {direction_emoji} {a.get('prediction', '')}"
            f" (신뢰도: {a.get('confidence', 0):.0%})\n"
            f"근거: {a.get('reasoning', '')[:200]}\n"
        )
    text = "\n".join(lines)

    try:
        bot = _bot()
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="Markdown",
        )
        return True
    except TelegramError as e:
        print(f"[telegram] Send failed to {chat_id}: {e}")
        return False


def send_report_sync(chat_id: str, tickers: list[str], analyses: list[dict]) -> bool:
    return asyncio.run(send_report(chat_id, tickers, analyses))
