import logging

from telegram.ext import ApplicationBuilder

from config import Config
from interface import setup_handlers
from repo import UserRepository
from service import UserService

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


def run() -> None:

    config = Config.from_env()
    config.storage_path.mkdir(parents=True, exist_ok=True)

    user_repository = UserRepository(config)
    user_service = UserService(user_repository)

    application = ApplicationBuilder().token(config.api_key).build()
    application.bot_data["user_service"] = user_service

    setup_handlers(application)
    application.run_polling()


if __name__ == "__main__":
    run()
