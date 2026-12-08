from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from starlette.requests import Request

from whats_hot_api.models import RouterData
from whats_hot_api.routes.gold._common import (
    GOLD_CACHE_TTL,
    WEB_HEADERS,
    gold_item,
    gold_quote,
    gold_response,
)
from whats_hot_api.utils.get_time import CHINA_TZ
from whats_hot_api.utils.http_client import get

ROUTE_NAME = "chowsangsang"
SOURCE_LINK = "https://cn.chowsangsang.com/gold-price/"
_API_URL = "https://cn.chowsangsang.com/data/goldprice/goldprice-chn.json"

ROUTE_META: dict = {
    "name": ROUTE_NAME,
    "title": "周生生",
    "description": "周生生中国内地黄金、铂金与生生金宝人民币报价",
    "link": SOURCE_LINK,
}


def _parse_entry_date(value: object) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    match = re.fullmatch(
        r"(\d{2})/(\d{2})/(\d{4})\s+(\d{2}):(\d{2}):(\d{2})",
        text,
    )
    if match:
        day, month, year, hour, minute, second = (int(p) for p in match.groups())
        try:
            return datetime(
                year, month, day, hour, minute, second, tzinfo=CHINA_TZ
            ).isoformat()
        except ValueError:
            return None
    return text


def _extract_prices(payload: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(payload, dict):
        return {}
    rates = payload.get("goldRates")
    if not isinstance(rates, list):
        return {}
    rows: dict[str, dict[str, Any]] = {}
    for row in rates:
        if not isinstance(row, dict):
            continue
        code = str(row.get("type") or "").strip()
        if not code:
            continue
        rows[code] = {
            "price": row.get("ptRate"),
            "lastUpdateDate": _parse_entry_date(row.get("entryDate")),
        }
    return rows


async def handle_route(request: Request, no_cache: bool = False) -> RouterData:
    result = await get(
        url=_API_URL,
        headers={**WEB_HEADERS, "Referer": SOURCE_LINK},
        no_cache=no_cache,
        ttl=GOLD_CACHE_TTL,
        response_type="json",
    )
    rows = _extract_prices(result.data)
    jewellery_sell = rows.get("G_JW_SELL", {})
    jewellery_buyback = rows.get("G_JW_CNTPTBUY", {})
    jewellery_exchange = rows.get("G_JW_GPEXCH") or rows.get("007", {})
    jewellery_exchange_alt = rows.get("G_JW_JWEXCH") or rows.get("008", {})
    ingot_sell = rows.get("G_INGOT_SELL", {})
    ingot_buyback = rows.get("G_INGOT_CNTPTBUY", {})
    gold_button_sell = rows.get("G_RFINGOT_SELL", {})
    platinum_sell = rows.get("PT950_JW_SELL", {})
    platinum_exchange = rows.get("PT950_JW_GPEXCH") or rows.get("009", {})
    buyback_note = "回收价由品牌选定的第三方回收方提供，仅供指定门店参考"
    return gold_response(
        route_meta=ROUTE_META,
        result=result,
        items=[
            gold_item(
                item_id="gold-jewellery",
                title="足金饰品",
                url=SOURCE_LINK,
                quote_time=jewellery_sell.get("lastUpdateDate"),
                note=buyback_note,
                quotes=[
                    gold_quote(
                        quote_type="retail_sell",
                        value=jewellery_sell.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=jewellery_sell.get("lastUpdateDate"),
                    ),
                    gold_quote(
                        quote_type="buyback",
                        value=jewellery_buyback.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=jewellery_buyback.get("lastUpdateDate"),
                    ),
                    gold_quote(
                        quote_type="exchange",
                        value=jewellery_exchange.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=jewellery_exchange.get("lastUpdateDate"),
                    ),
                    gold_quote(
                        quote_type="exchange_jewellery",
                        value=jewellery_exchange_alt.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=jewellery_exchange_alt.get("lastUpdateDate"),
                    ),
                ],
            ),
            gold_item(
                item_id="investment-gold",
                title="生生金宝",
                url=SOURCE_LINK,
                quote_time=ingot_sell.get("lastUpdateDate"),
                note=buyback_note,
                quotes=[
                    gold_quote(
                        quote_type="retail_sell",
                        value=ingot_sell.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=ingot_sell.get("lastUpdateDate"),
                    ),
                    gold_quote(
                        quote_type="buyback",
                        value=ingot_buyback.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=ingot_buyback.get("lastUpdateDate"),
                    ),
                ],
            ),
            gold_item(
                item_id="gold-button",
                title="黄金金扣",
                url=SOURCE_LINK,
                quote_time=gold_button_sell.get("lastUpdateDate"),
                quotes=[
                    gold_quote(
                        quote_type="retail_sell",
                        value=gold_button_sell.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=gold_button_sell.get("lastUpdateDate"),
                    )
                ],
            ),
            gold_item(
                item_id="platinum-950",
                title="Pt950铂金饰品",
                url=SOURCE_LINK,
                metal="platinum",
                quote_time=platinum_sell.get("lastUpdateDate"),
                quotes=[
                    gold_quote(
                        quote_type="retail_sell",
                        value=platinum_sell.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=platinum_sell.get("lastUpdateDate"),
                    ),
                    gold_quote(
                        quote_type="exchange",
                        value=platinum_exchange.get("price"),
                        currency="CNY",
                        unit="gram",
                        quote_time=platinum_exchange.get("lastUpdateDate"),
                    ),
                ],
            ),
        ],
    )
