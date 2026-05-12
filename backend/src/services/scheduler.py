"""APScheduler for periodic Telegram report dispatch."""
from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from src.config import settings

_scheduler = BackgroundScheduler()


def _dispatch_subscriptions():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.db.models import Subscription
    from src.agent.pipeline import run_query
    from src.db.models import AgentMode
    from src.services.telegram import send_report_sync
    from datetime import date

    engine = create_engine(settings.database_url,
                           connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)

    with SessionLocal() as db:
        subs = db.query(Subscription).filter(Subscription.active == True).all()
        for sub in subs:
            analyses = []
            for ticker in sub.tickers:
                try:
                    result = run_query(
                        db=db,
                        query=f"{ticker} 오늘 분석해줘",
                        context_date=date.today(),
                        mode=AgentMode.test,
                    )
                    analyses.append(result)
                except Exception as e:
                    print(f"[scheduler] {ticker} analysis failed: {e}")
            if analyses:
                send_report_sync(sub.chat_id, sub.tickers, analyses)


def start_scheduler():
    # Run every hour to check subscriptions (actual time-match inside dispatch)
    _scheduler.add_job(
        _dispatch_subscriptions,
        trigger=CronTrigger(minute=0),  # top of every hour
        id="subscription_dispatch",
        replace_existing=True,
    )
    _scheduler.start()
    print("[scheduler] Started")


def stop_scheduler():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        print("[scheduler] Stopped")
