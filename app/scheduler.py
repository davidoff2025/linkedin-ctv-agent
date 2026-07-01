from __future__ import annotations

from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import Settings


def start_scheduler(settings: Settings, job) -> None:
    hour, minute = [int(part) for part in settings.daily_run_time.split(":", 1)]
    scheduler = BlockingScheduler(timezone=ZoneInfo(settings.timezone))
    scheduler.add_job(job, "cron", hour=hour, minute=minute, id="daily_ctv_linkedin_agent")
    scheduler.start()
