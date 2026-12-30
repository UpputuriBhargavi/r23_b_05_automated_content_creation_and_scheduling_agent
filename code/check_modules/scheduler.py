
import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor

from modules.database import get_due_posts, update_status
from modules.publisher import publish_post


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

_scheduler = None


# --------------------------------------------------
# PUBLISH DUE POSTS
# --------------------------------------------------

def _job():

    logger.info("Checking for scheduled posts...")

    try:
        now = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        posts = get_due_posts(now)

        if not posts:
            logger.info("No posts are due for publishing.")
            return

        for post in posts:

            try:
                logger.info(
                    "Publishing post ID: %s",
                    post["id"]
                )

                result = publish_post(post)

                update_status(
                    post["id"],
                    "Published",
                    result
                )

                logger.info(
                    "Post %s published successfully.",
                    post["id"]
                )

            except Exception as exc:

                logger.exception(
                    "Publishing failed for post %s",
                    post.get("id")
                )

                update_status(
                    post["id"],
                    "Publish failed",
                    str(exc)
                )

    except Exception:

        logger.exception(
            "Scheduler job encountered an error."
        )


# --------------------------------------------------
# START SCHEDULER
# --------------------------------------------------

def start_scheduler():

    global _scheduler

    if _scheduler is None or not _scheduler.running:

        executors = {
            "default": ThreadPoolExecutor(5)
        }

        job_defaults = {
            "coalesce": True,
            "max_instances": 1,
            "misfire_grace_time": 300
        }

        _scheduler = BackgroundScheduler(
            timezone="Asia/Kolkata",
            executors=executors,
            job_defaults=job_defaults
        )

        _scheduler.add_job(
            _job,
            trigger="interval",
            seconds=30,
            id="publish_due_posts",
            replace_existing=True,
            coalesce=True,
            max_instances=1,
            misfire_grace_time=300
        )

        _scheduler.start()

        logger.info(
            "Content publishing scheduler started successfully."
        )

    else:

        logger.info(
            "Content publishing scheduler is already running."
        )

    return _scheduler
