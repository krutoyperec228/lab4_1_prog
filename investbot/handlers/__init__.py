"""Явная регистрация обработчиков; порядок маршрутов виден в одном месте."""

from telegram.ext import CallbackQueryHandler, CommandHandler, MessageHandler, filters

from .custom_handlers import favorites, search
from .default_handlers import common, errors


def register_handlers(application):
    for name, handler in {
        "start": common.start,
        "help": common.help_command,
        "search": search.search_command,
        "favorites": favorites.show,
    }.items():
        application.add_handler(CommandHandler(name, handler))
    for pattern, handler in [
        (r"^(quote|refresh):", search.quote_callback),
        (r"^fav:", favorites.favorite_callback),
        (r"^remove:", favorites.remove_from_list),
    ]:
        application.add_handler(CallbackQueryHandler(handler, pattern=pattern))
    application.add_handler(CallbackQueryHandler(common.stale_button))
    for label, handler in {
        "Поиск": search.search_prompt,
        "Избранное": favorites.show,
        "Помощь": common.help_command,
    }.items():
        application.add_handler(MessageHandler(filters.Regex(f"^{label}$"), handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, search.text_search)
    )
    application.add_handler(MessageHandler(filters.COMMAND, common.unknown_command))
    application.add_handler(MessageHandler(filters.ALL, common.unsupported))
    application.add_error_handler(errors.handle_error)
