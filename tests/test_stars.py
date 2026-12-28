from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from bot.config import Settings
from bot.db import Base, User, utcnow, has_purchase
from bot.handlers.payments import accept_terms, pre_checkout, payment_success, refund
from bot.payments_service import send_level_invoice, PurchaseNotAllowed

@pytest.mark.asyncio
@pytest.mark.parametrize("level,price", [("medium", 50), ("hard", 100)])
async def test_stars(level, price):
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sf = async_sessionmaker(engine, expire_on_commit=False)
    cfg = Settings(_env_file=None, database_url="unused", bot_token="123456:TEST",
                   webapp_url="https://example.org", admin_ids="10", free_user_ids="10")
    bot = AsyncMock()
    async with sf() as db:
        db.add_all([User(user_id=i, age_confirmed_at=utcnow()) for i in [10, 11]])
        await db.commit()
    for uid in [10, 12]:
        with pytest.raises(PurchaseNotAllowed):
            await send_level_invoice(bot, cfg, sf, uid, level)
    await send_level_invoice(bot, cfg, sf, 11, level)
    bot.send_invoice.assert_not_called()
    data = bot.send_message.await_args.kwargs["reply_markup"].inline_keyboard[0][0].callback_data
    cb = Obj(data=data, from_user=Obj(id=11), message=Obj(chat=Obj(id=11)), answer=AsyncMock())
    await accept_terms(cb, bot, cfg, sf)
    invoice = bot.send_invoice.await_args.kwargs
    assert len(invoice["title"]) <= 32
    assert invoice["prices"][0].amount == price and invoice["currency"] == "XTR"
    q = Obj(invoice_payload=invoice["payload"], currency="XTR", total_amount=price+1,
            from_user=cb.from_user, answer=AsyncMock())
    await pre_checkout(q, cfg, sf)
    assert not q.answer.await_args.kwargs["ok"]
    q.total_amount = price
    await pre_checkout(q, cfg, sf)
    q.answer.assert_awaited_with(ok=True)
    async with sf() as db:
        assert not await has_purchase(db, 11, level)
    q.telegram_payment_charge_id = "test_charge"
    msg = Obj(successful_payment=q, from_user=cb.from_user, answer=AsyncMock())
    for _ in range(2):
        await payment_success(msg, bot, cfg, sf)
    bot.refund_star_payment.assert_not_called()
    async with sf() as db:
        assert await has_purchase(db, 11, level)
    await pre_checkout(q, cfg, sf)
    assert not q.answer.await_args.kwargs["ok"]
    await refund(Obj(from_user=Obj(id=10), answer=AsyncMock()), Obj(args="test_charge"), bot, cfg, sf)
    bot.refund_star_payment.assert_awaited_once()
    async with sf() as db:
        assert not await has_purchase(db, 11, level)
    await engine.dispose()
