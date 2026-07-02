import asyncio
from datetime import datetime, timezone

from src.core.celery_app import celery_app


@celery_app.task(bind=True)
def create_backup(self):
    import subprocess
    from src.config import settings

    db_url = settings.database_url
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{timestamp}.sql"

    try:
        if "postgresql" in db_url:
            import re
            match = re.match(r"postgresql(\+asyncpg)?://(.+):(.+)@(.+):(\d+)/(.+)", db_url)
            if match:
                user = match.group(2)
                password = match.group(3)
                host = match.group(4)
                port = match.group(5)
                dbname = match.group(6)
                cmd = [
                    "pg_dump",
                    f"postgresql://{user}:{password}@{host}:{port}/{dbname}",
                    "-f", filename,
                ]
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    return {"file": filename, "status": "ok"}
                return {"error": result.stderr, "status": "failed"}
        return {"status": "skipped", "reason": "non-postgresql database"}
    except Exception as e:
        return {"error": str(e), "status": "failed"}
