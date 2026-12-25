"""Локальная БД и имитация Telegram. Stars не списываются."""
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.config import Settings
from bot.db import Base, User, has_purchase, utcnow
from bot.handlers.payments import payment_success, pre_checkout, refund_notification
from bot.payments_service import PurchaseNotAllowed, send_level_invoice


@pytest.mark.asyncio
@pytest.mark.parametrize("level,price", [("medium", 50), ("hard", 100)])
async def test_payment_cycle(level, price):
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    db = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(bot_token="123:test", database_url="unused",
                        webapp_url="https://example.org", free_user_ids="77")
    bot = AsyncMock()
    bot.create_invoice_link.return_value = "https://t.me/$test"
    async with db.begin() as s:
        s.add_all([User(user_id=i, age_confirmed_at=utcnow() if i != 33 else None)
                   for i in [11, 33, 77]])
    for uid in (33, 77):
        with pytest.raises(PurchaseNotAllowed):
            await send_level_invoice(bot, settings, db, uid, level)
    with pytest.raises(PurchaseNotAllowed):
        await send_level_invoice(bot, settings, db, 11, level)
    settings.admin_ids = "77"
    assert await send_level_invoice(bot, settings, db, 11, level, inline=True) == "https://t.me/$test"
    invoice = bot.create_invoice_link.await_args.kwargs
    assert invoice["prices"][0].amount == price and invoice["currency"] == "XTR"
    async def checkout(uid=11, amount=price, currency="XTR"):
        q = Obj(invoice_payload=invoice["payload"], from_user=Obj(id=uid),
                currency=currency, total_amount=amount, answer=AsyncMock())
        await pre_checkout(q, settings, db)
        return q.answer.await_args.kwargs["ok"]
    assert not await checkout(uid=12)
    assert not await checkout(amount=1)
    assert not await checkout(currency="USD")
    assert await checkout()
    async def access():
        async with db() as s:
            return await has_purchase(s, 11, level)
    assert not await access()
    payment = Obj(invoice_payload=invoice["payload"], currency="XTR",
                  total_amount=price, telegram_payment_charge_id="charge1")
    msg = Obj(from_user=Obj(id=11), successful_payment=payment, answer=AsyncMock())
    await payment_success(msg, bot, settings, db)
    assert await access()
    assert not await checkout()
    await payment_success(msg, bot, settings, db)
    bot.refund_star_payment.assert_not_called()
    payment.telegram_payment_charge_id = "charge2"
    await payment_success(msg, bot, settings, db)
    bot.refund_star_payment.assert_awaited_once_with(user_id=11, telegram_payment_charge_id="charge2")
    payment.telegram_payment_charge_id = "charge1"
    await refund_notification(Obj(refunded_payment=payment), db)
    assert not await access()
    await payment_success(msg, bot, settings, db)
    assert not await access()
    assert await checkout()
    payment.telegram_payment_charge_id = "charge3"
    await payment_success(msg, bot, settings, db)
    assert await access()
    await engine.dispose()
