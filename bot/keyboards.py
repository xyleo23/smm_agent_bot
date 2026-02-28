"""Inline keyboards for the SMM bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu with Settings and Add Source buttons."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings"),
        InlineKeyboardButton(text="➕ Добавить источник", callback_data="add_source"),
    )
    return builder.as_markup()


def get_settings_keyboard(current_tone: str, is_auto_publish: bool) -> InlineKeyboardMarkup:
    """
    Settings keyboard with tone selection and autopublish toggle.
    
    Args:
        current_tone: Current tone setting ('Экспертный', 'Сленг', 'Продающий')
        is_auto_publish: Current autopublish status
    """
    builder = InlineKeyboardBuilder()
    
    # Tone selection buttons
    tones = ["Экспертный", "Сленг", "Продающий"]
    for tone in tones:
        marker = "✓ " if tone == current_tone else ""
        builder.button(
            text=f"{marker}{tone}",
            callback_data=f"tone_{tone}"
        )
    builder.adjust(3)
    
    # Autopublish toggle
    auto_status = "Вкл" if is_auto_publish else "Выкл"
    builder.row(
        InlineKeyboardButton(
            text=f"🤖 Автопубликация: {auto_status}",
            callback_data="toggle_autopublish"
        )
    )
    
    # Back button
    builder.row(
        InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_menu")
    )
    
    return builder.as_markup()


def get_post_actions_keyboard(post_id: str | None = None) -> InlineKeyboardMarkup:
    """
    Post review keyboard with Approve, Rewrite, Delete actions.
    
    Args:
        post_id: Optional post identifier for tracking
    """
    builder = InlineKeyboardBuilder()
    
    # Use post_id in callback_data if provided, otherwise generic actions
    approve_data = f"approve_{post_id}" if post_id else "approve"
    rewrite_data = f"rewrite_{post_id}" if post_id else "rewrite"
    delete_data = f"delete_{post_id}" if post_id else "delete"
    
    builder.row(
        InlineKeyboardButton(text="✅ Одобрить", callback_data=approve_data),
        InlineKeyboardButton(text="✏️ Переписать", callback_data=rewrite_data),
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить", callback_data=delete_data),
    )
    
    return builder.as_markup()
