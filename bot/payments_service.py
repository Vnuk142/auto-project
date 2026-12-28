"""Единая функция выдачи счёта для чата, WebApp и API."""
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import LabeledPrice, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import Settings
from bot.db import User, has_purchase

logger = logging.getLogger(__name__)
LEVEL_NAMES = {"medium": "Искушение", "hard": "Страсть + Без комплексов"}


TERMS = (
    "Фанты для двоих · 18+\n"
    "Играйте только по взаимному согласию. Любое задание можно пропустить.\n"
    "Оплата разовая, без подписки. Выбранный уровень открывается постоянно "
    "для этого аккаунта Telegram после подтверждения платежа. «Страсть» и «Без комплексов» входят в один пакет. «Искушение» продаётся отдельно.\n"
    "При повторном списании, проблеме с доступом или для запроса возврата "
    "напишите /paysupport и описание проблемы в личном чате бота. "
    "Обращения рассматривает владелец игры, поддержка Telegram покупки не обслуживает. "
    "При возврате доступ к этому уровню закрывается."
)


class PurchaseNotAllowed(Exception):
    pass


async def send_level_invoice(
    bot: Bot,
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
    user_id: int,
    level: str,
    *, accepted_amount: int | None = None,
) -> None:
    if level not in LEVEL_NAMES:
        raise PurchaseNotAllowed("Неизвестный платный уровень")
    async with session_factory() as session:
        user = await session.get(User, user_id)
        if not user or not user.age_confirmed_at:
            raise PurchaseNotAllowed("Сначала подтвердите 18+ командой /start")
        if user_id in settings.free_user_id_set:
            raise PurchaseNotAllowed("Для вашего аккаунта этот уровень открыт бесплатно. Запустите игру!")
        if await has_purchase(session, user_id, level):
            raise PurchaseNotAllowed("Этот уровень уже куплен")
    amount = settings.prices[level]
    if not settings.admin_id_set:
        raise PurchaseNotAllowed("Покупки временно недоступны.")
    if accepted_amount != amount:
        await bot.send_message(
            user_id, f"{TERMS}\n\nУровень «{LEVEL_NAMES[level]}» — {amount} ⭐",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                text="Принимаю условия · получить счёт",
                callback_data=f"terms:{level}:{amount}:{user_id}",
            )]]),
        )
        return
    try:
        await bot.send_invoice(
            start_parameter=f"buy_{level}",
            chat_id=user_id,
            title=f"Фанты · {LEVEL_NAMES[level]}",
            description="Постоянный доступ к уровню игры для совершеннолетних.",
            payload=f"v2:level:{level}:{user_id}",
            currency="XTR",
            prices=[LabeledPrice(label=f"Уровень {LEVEL_NAMES[level]}", amount=settings.prices[level])],
            # Для XTR provider_token по текущей спецификации Bot API ОПУСКАЕТСЯ.
        )
        logger.info("Счёт отправлен: user=%s, level=%s", user_id, level)
    except TelegramAPIError:
        logger.exception("Не удалось отправить инвойс: user=%s level=%s", user_id, level)
        raise
