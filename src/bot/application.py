from aiogram import Dispatcher, Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from src.config import settings
from src.bot.middlewares.i18n import I18nMiddleware
from src.bot.middlewares.user import UserRegisterMiddleware
from src.bot.middlewares.throttle import ThrottleMiddleware
from src.bot.handlers import start, main_menu, search, notifications as user_notifications
from src.bot.handlers.admin import apartments as admin_apartments
from src.bot.handlers.admin import status as admin_status
from src.bot.handlers.admin import reports as admin_reports
from src.bot.handlers.admin import users as admin_users
from src.bot.handlers.admin import broadcast as admin_broadcast
from src.bot.handlers.admin import cities as admin_cities
from src.bot.handlers.admin import promotions as admin_promotions
from src.bot.handlers.admin import tools as admin_tools


async def create_dispatcher() -> Dispatcher:
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.message.middleware(UserRegisterMiddleware())
    dp.callback_query.middleware(UserRegisterMiddleware())
    dp.message.middleware(I18nMiddleware())
    dp.callback_query.middleware(I18nMiddleware())
    dp.message.middleware(ThrottleMiddleware(rate=15, per=60))
    dp.callback_query.middleware(ThrottleMiddleware(rate=20, per=60))
    dp.include_router(start.router)
    dp.include_router(main_menu.router)
    dp.include_router(user_notifications.router)
    dp.include_router(search.router)
    dp.include_router(admin_apartments.router)
    dp.include_router(admin_status.router)
    dp.include_router(admin_reports.router)
    dp.include_router(admin_users.router)
    dp.include_router(admin_broadcast.router)
    dp.include_router(admin_cities.router)
    dp.include_router(admin_promotions.router)
    dp.include_router(admin_tools.router)
    return dp


async def create_bot() -> Bot:
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    return bot


async def start_bot():
    bot = await create_bot()
    dp = await create_dispatcher()
    if settings.bot_webhook_url:
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
        from aiohttp import web
        app = web.Application()
        webhook_requests_handler = SimpleRequestHandler(
            dispatcher=dp,
            bot=bot,
            secret_token=settings.bot_webhook_secret,
        )
        webhook_requests_handler.register(app, path="/webhook")
        setup_application(app, dp, bot=bot)
        runner = web.AppRunner(app)
        await runner.setup()
        return runner, bot
    else:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
