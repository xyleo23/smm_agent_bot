"""Bot module - aiogram handlers and Telegram logic."""

from bot.handlers import router as handlers_router
from bot.keyboards import (
    get_main_menu_keyboard,
    get_settings_keyboard,
    get_post_actions_keyboard,
)

__all__ = [
    "handlers_router",
    "get_main_menu_keyboard",
    "get_settings_keyboard",
    "get_post_actions_keyboard",
]
