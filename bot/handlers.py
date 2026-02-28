"""Bot handlers for commands and callbacks."""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from database import get_settings, update_settings, add_source, source_exists
from bot.keyboards import (
    get_main_menu_keyboard,
    get_settings_keyboard,
    get_post_actions_keyboard,
)


router = Router()


# FSM states for adding source
class AddSourceStates(StatesGroup):
    waiting_for_url = State()


# --- Command Handlers ---

@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Handle /start command - show main menu with current settings."""
    settings = await get_settings()
    
    auto_status = "включена" if settings["is_auto_publish"] else "выключена"
    
    welcome_text = (
        "👋 <b>Добро пожаловать в SMM Agent Bot!</b>\n\n"
        "📊 <b>Текущие настройки:</b>\n"
        f"🎨 Тон: <i>{settings['current_tone']}</i>\n"
        f"🤖 Автопубликация: <i>{auto_status}</i>\n"
        f"⏱ Интервал парсинга: <i>{settings['parse_interval_minutes']} минут</i>\n\n"
        "Выберите действие:"
    )
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


# --- Callback Handlers ---

@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery) -> None:
    """Show settings menu with current configuration."""
    settings = await get_settings()
    
    auto_status = "включена" if settings["is_auto_publish"] else "выключена"
    
    settings_text = (
        "⚙️ <b>Настройки бота</b>\n\n"
        f"🎨 <b>Текущий тон:</b> {settings['current_tone']}\n"
        f"🤖 <b>Автопубликация:</b> {auto_status}\n\n"
        "Выберите параметр для изменения:"
    )
    
    await callback.message.edit_text(
        settings_text,
        reply_markup=get_settings_keyboard(
            settings["current_tone"],
            settings["is_auto_publish"]
        ),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("tone_"))
async def change_tone(callback: CallbackQuery) -> None:
    """Change tone setting."""
    tone = callback.data.split("tone_", 1)[1]
    
    await update_settings(current_tone=tone)
    settings = await get_settings()
    
    auto_status = "включена" if settings["is_auto_publish"] else "выключена"
    
    settings_text = (
        "⚙️ <b>Настройки бота</b>\n\n"
        f"🎨 <b>Текущий тон:</b> {settings['current_tone']}\n"
        f"🤖 <b>Автопубликация:</b> {auto_status}\n\n"
        "Выберите параметр для изменения:"
    )
    
    await callback.message.edit_text(
        settings_text,
        reply_markup=get_settings_keyboard(
            settings["current_tone"],
            settings["is_auto_publish"]
        ),
        parse_mode="HTML"
    )
    await callback.answer(f"✅ Тон изменён на: {tone}")


@router.callback_query(F.data == "toggle_autopublish")
async def toggle_autopublish(callback: CallbackQuery) -> None:
    """Toggle autopublish setting."""
    settings = await get_settings()
    new_value = not settings["is_auto_publish"]
    
    await update_settings(is_auto_publish=new_value)
    
    updated_settings = await get_settings()
    auto_status = "включена" if updated_settings["is_auto_publish"] else "выключена"
    
    settings_text = (
        "⚙️ <b>Настройки бота</b>\n\n"
        f"🎨 <b>Текущий тон:</b> {updated_settings['current_tone']}\n"
        f"🤖 <b>Автопубликация:</b> {auto_status}\n\n"
        "Выберите параметр для изменения:"
    )
    
    await callback.message.edit_text(
        settings_text,
        reply_markup=get_settings_keyboard(
            updated_settings["current_tone"],
            updated_settings["is_auto_publish"]
        ),
        parse_mode="HTML"
    )
    
    status_emoji = "✅" if new_value else "❌"
    await callback.answer(f"{status_emoji} Автопубликация: {auto_status}")


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery) -> None:
    """Return to main menu."""
    settings = await get_settings()
    
    auto_status = "включена" if settings["is_auto_publish"] else "выключена"
    
    welcome_text = (
        "👋 <b>SMM Agent Bot</b>\n\n"
        "📊 <b>Текущие настройки:</b>\n"
        f"🎨 Тон: <i>{settings['current_tone']}</i>\n"
        f"🤖 Автопубликация: <i>{auto_status}</i>\n"
        f"⏱ Интервал парсинга: <i>{settings['parse_interval_minutes']} минут</i>\n\n"
        "Выберите действие:"
    )
    
    await callback.message.edit_text(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "add_source")
async def start_add_source(callback: CallbackQuery, state: FSMContext) -> None:
    """Start FSM flow for adding new source."""
    await callback.message.answer(
        "📎 <b>Добавление источника</b>\n\n"
        "Отправьте URL источника, который нужно добавить:\n"
        "<i>(Например: https://example.com/rss)</i>",
        parse_mode="HTML"
    )
    await state.set_state(AddSourceStates.waiting_for_url)
    await callback.answer()


@router.message(AddSourceStates.waiting_for_url)
async def process_source_url(message: Message, state: FSMContext) -> None:
    """Process URL from user and add to database."""
    url = message.text.strip()
    
    # Basic URL validation
    if not url.startswith(("http://", "https://")):
        await message.answer(
            "❌ Неверный формат URL. Адрес должен начинаться с http:// или https://\n"
            "Попробуйте ещё раз:"
        )
        return
    
    # Check if source already exists
    if await source_exists(url):
        await message.answer(
            "⚠️ Этот источник уже добавлен.\n\n"
            "Отправьте другой URL или используйте /start для возврата в меню."
        )
        return
    
    # Add source to database
    try:
        await add_source(url)
        await message.answer(
            f"✅ <b>Источник успешно добавлен!</b>\n\n"
            f"📎 URL: <code>{url}</code>\n\n"
            "Используйте /start для возврата в главное меню.",
            parse_mode="HTML"
        )
        await state.clear()
    except Exception as e:
        await message.answer(
            f"❌ <b>Ошибка при добавлении источника:</b>\n"
            f"<code>{str(e)}</code>\n\n"
            "Попробуйте ещё раз или используйте /start для возврата в меню.",
            parse_mode="HTML"
        )


# --- Post Action Handlers (Stubs) ---

@router.callback_query(F.data.startswith("approve"))
async def approve_post(callback: CallbackQuery) -> None:
    """Approve post - stub implementation."""
    await callback.message.delete()
    await callback.answer("✅ Пост одобрен и будет опубликован!", show_alert=True)


@router.callback_query(F.data.startswith("rewrite"))
async def rewrite_post(callback: CallbackQuery) -> None:
    """Rewrite post - stub implementation."""
    await callback.answer("✏️ Переписываю пост...", show_alert=True)
    await callback.message.edit_text(
        "✏️ <b>Пост отправлен на переписывание</b>\n\n"
        "Новая версия появится через несколько секунд.",
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("delete"))
async def delete_post(callback: CallbackQuery) -> None:
    """Delete post - stub implementation."""
    await callback.message.delete()
    await callback.answer("🗑 Пост удалён", show_alert=True)
