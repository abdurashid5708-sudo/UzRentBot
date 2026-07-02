import asyncio
import sys
from loguru import logger
from src.config import settings
from src.core.database import init_db, close_db
from src.core.storage import init_storage, close_storage
from src.utils.i18n import I18n
from pathlib import Path


async def startup():
    logger.info("Starting up...")
    await init_db()
    # await init_storage()  # Temporarily disabled MinIO
    translations_dir = Path(__file__).parent / "translations"
    I18n.load_fallback(translations_dir)
    logger.info("Startup complete")


async def shutdown():
    logger.info("Shutting down...")
    await close_db()
    await close_storage()
    logger.info("Shutdown complete")


async def run_bot():
    await startup()
    try:
        from src.bot.application import start_bot
        await start_bot()
    except KeyboardInterrupt:
        pass
    finally:
        await shutdown()


def run_api():
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


def main():
    logger.add(
        "logs/bot.log",
        rotation="10 MB",
        retention="30 days",
        level=settings.log_level,
    )
    mode = sys.argv[1] if len(sys.argv) > 1 else "bot"
    if mode == "bot":
        asyncio.run(run_bot())
    elif mode == "api":
        run_api()
    elif mode == "all":
        import multiprocessing
        p1 = multiprocessing.Process(target=asyncio.run, args=(run_bot(),))
        p2 = multiprocessing.Process(target=run_api)
        p1.start()
        p2.start()
        p1.join()
        p2.join()
    else:
        print("Usage: python -m src.main [bot|api|all]")


if __name__ == "__main__":
    main()
