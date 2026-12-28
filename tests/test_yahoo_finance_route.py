from __future__ import annotations

import json
from copy import deepcopy

import pytest
from starlette.requests import Request

from whats_hot_api.routes.hotlist import yahoo_finance
from whats_hot_api.utils.http_client import RequestResult


def _request(board_type: str | None = None) -> Request:
    query = f"type={board_type}".encode() if board_type else b""
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/yahoo-finance/default",
        "query_string": query,
        "headers": [],
    })


def _quote(index: int, **overrides: object) -> dict:
    row = {
        "symbol": f"STK{index}",
        "shortName": f"Stock {index}",
        "longName": f"Stock {index} Incorporated",
        "quoteType": "EQUITY",
        "regularMarketPrice": 100.0 + index,
        "regularMarketChangePercent": 5.0 - index / 10,
        "regularMarketVolume": 1_000_000 - index,
        "averageDailyVolume3Month": 800_000,
        "marketCap": 2_000_000_000,
        "fiftyTwoWeekChangePercent": 50.0 - index,
        "trendingScore": {"raw": 100.0 - index},
        "fullExchangeName": "NasdaqGS",
        "companyLogoUrl": f"https://s.yimg.com/logo/{index}.png",
    }
    row.update(overrides)
    return row


def _market_html(
    rows: list[dict] | None = None,
    board_type: str = "trending",
    *,
    active: bool = True,
) -> str:
    payload = rows or [_quote(index) for index in range(1, 26)]
    _, heading, tab_id = yahoo_finance._MARKET_TYPES[board_type]
    rendered_rows = "".join(
        f"""
        <tr data-testid="data-table-v2-row">
          <td data-testid-cell="ticker"><a href="/quote/{row['symbol']}/">{row['symbol']}</a></td>
          <td data-testid-cell="companyshortname.raw">{row['shortName']}</td>
          <td data-testid-cell="full_day_price">
            <span data-testid="change">{row['regularMarketPrice']}</span>
            <fin-streamer data-field="fulldayChangePercent"
              data-value="{row['regularMarketChangePercent']}"></fin-streamer>
          </td>
          <td data-testid-cell="dayvolume">1.00M</td>
          <td data-testid-cell="avgdailyvol3m">800.00K</td>
          <td data-testid-cell="intradaymarketcap">2.00B</td>
          <td data-testid-cell="fiftytwowkpercentchange">+50.00%</td>
        </tr>
        """
        for row in payload
    )
    return f"""
      <html><h1>{heading}</h1>
      <a id="{tab_id}" aria-selected="{str(active).lower()}"></a>
      <div data-testid="markets-table-wrapper"><table><tbody>
      {rendered_rows}
      </tbody></table></div></html>
    """


def _news_html():
    def edge(path, premium=False):
        return {"node": {"asset": {
            "title": "Story", "isPremiumNews": premium,
            "contentAttributes": {
                "clickthroughUrl": "https://finance.yahoo.com/news/" + path,
                "summary": "Market summary", "pubDate": "2026-07-18T00:00:00Z",
            },
        }}}

    edges = [edge("first/?src=a"), edge("first?src=b"), edge("second"), edge("premium", True)]
    body = json.dumps({"data": {"lightyearList": {"main": {"edges": edges}}}})
    return (
        '<h1>Latest News</h1><script data-sveltekit-fetched '
        'data-url="https://nexus-finance-prod.media.yahoo.com/">'
        + json.dumps({"body": body}) + "</script>"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("board", [None, "news"])
async def test_yahoo_finance_preserves_existing_news_default(monkeypatch, board):
    async def fake_get(**kwargs):
        assert kwargs["url"] == "https://finance.yahoo.com/topic/latest-news/"
        assert kwargs["no_cache"] is True
        assert kwargs["response_type"] == "text"
        assert kwargs["ttl"] == yahoo_finance.config.NEWSFLASH_CACHE_TTL
        return RequestResult(False, "2026-07-18T01:00:00+00:00", _news_html())

    monkeypatch.setattr(yahoo_finance, "get", fake_get)
    result = await yahoo_finance.handle_route(_request(board), True)
    assert result.kind == "newsflash"
    assert result.type == "财经新闻"
    assert result.total == 2
    assert len({item.id for item in result.data}) == 2
    assert all(item.id.startswith("yf-") for item in result.data)
    assert result.data[0].content == "Market summary"
    assert result.data[0].contentStatus == "summary"
    assert result.data[0].timestamp == 1784332800000
    assert result.updateTime == "2026-07-18T01:00:00+00:00"


@pytest.mark.asyncio
@pytest.mark.parametrize("html", ["<h1>Sign in</h1>", _news_html().replace("Market summary", "")])
async def test_yahoo_finance_rejects_missing_news(monkeypatch, html):
    async def fake_get(**kwargs):
        return RequestResult(False, "2026-07-18T01:00:00+00:00", html)

    monkeypatch.setattr(yahoo_finance, "get", fake_get)
    with pytest.raises(ValueError, match="Latest News"):
        await yahoo_finance.handle_route(_request("news"), True)


@pytest.mark.asyncio
async def test_yahoo_finance_fetches_official_market_table(monkeypatch):
    async def fake_get(**kwargs):
        assert kwargs["url"] == "https://finance.yahoo.com/markets/stocks/gainers/"
        assert kwargs["response_type"] == "text"
        assert kwargs["cache_key"] == "yahoo-finance:stocks:day-gainers:top-25"
        return RequestResult(
            False,
            "2026-07-18T00:00:00+00:00",
            _market_html(board_type="day-gainers"),
        )

    monkeypatch.setattr(yahoo_finance, "get", fake_get)
    result = await yahoo_finance.handle_route(_request("day-gainers"), True)

    assert result.type == "当日涨幅榜"
    assert result.total == 25
    assert result.data[0].id == "STK1"
    assert result.data[0].title == "STK1 · Stock 1"
    assert result.data[0].url == "https://finance.yahoo.com/quote/STK1/"
    assert "当日涨跌 +4.90%" in (result.data[0].desc or "")
    assert result.data[0].hot == 490


@pytest.mark.asyncio
async def test_yahoo_finance_fetches_trending_equities_from_official_page(monkeypatch):
    rows = [_quote(index) for index in range(1, 26)]

    async def fake_get(**kwargs):
        assert kwargs["url"] == "https://finance.yahoo.com/markets/stocks/trending/"
        assert kwargs["response_type"] == "text"
        return RequestResult(
            False,
            "2026-07-18T00:00:00+00:00",
            _market_html(rows),
        )

    monkeypatch.setattr(yahoo_finance, "get", fake_get)
    result = await yahoo_finance.handle_route(_request("trending"), True)

    assert result.type == "热门股票"
    assert result.total == 25
    assert result.data[0].id == "STK1"
    assert result.data[-1].id == "STK25"
    assert result.data[0].hot is None
    assert "成交量 1.00M" in (result.data[0].desc or "")
    assert "52 周涨跌 +50.00%" in (result.data[0].desc or "")


def test_yahoo_finance_market_parser_skips_duplicate_or_wrong_link_rows():
    rows = [_quote(index) for index in range(1, 26)]
    duplicate = deepcopy(rows)
    duplicate[1]["symbol"] = duplicate[0]["symbol"]
    parsed = yahoo_finance._parse_trending(_market_html(duplicate))
    assert len(parsed) == 24
    assert len({item.id for item in parsed}) == 24

    wrong_link = _market_html(rows).replace(
        'href="/quote/STK1/"', 'href="/quote/OTHER/"', 1
    )
    parsed = yahoo_finance._parse_trending(wrong_link)
    assert len(parsed) == 24
    assert "STK1" not in {item.id for item in parsed}


def test_yahoo_finance_trending_rejects_wrong_page_and_short_universe():
    rows = [_quote(index) for index in range(1, 26)]
    wrong_page = _market_html(rows, board_type="day-gainers")
    assert yahoo_finance._parse_trending(wrong_page) == []
    assert yahoo_finance._parse_trending(
        _market_html(rows[: yahoo_finance._TRENDING_MIN_ROWS - 1])
    ) == []


def test_yahoo_finance_non_trending_requires_complete_top_25():
    rows = [_quote(index) for index in range(1, 26)]
    _, heading, tab_id = yahoo_finance._MARKET_TYPES["day-gainers"]

    assert yahoo_finance._parse_market_table(
        _market_html(rows[:10], board_type="day-gainers"),
        "day-gainers",
        heading,
        tab_id,
    ) == []

@pytest.mark.parametrize("board", list(yahoo_finance._MARKET_TYPES))
def test_market_table_preserves_source_order(board):
    _, heading, tab = yahoo_finance._MARKET_TYPES[board]
    parsed = yahoo_finance._parse_market_table(_market_html(board_type=board), board, heading, tab)
    assert [item.id for item in parsed] == [f"STK{i}" for i in range(1, 26)]
    assert "现价 101" in parsed[0].desc
    assert "当日涨跌 +4.90%" in parsed[0].desc


@pytest.mark.parametrize("override", [{}, {"total": 30}, {"canonicalName": "DAY_LOSERS"}, {"start": 1}])
def test_short_market_table_requires_complete_matching_screener(override):
    board = "day-gainers"
    _, heading, tab = yahoo_finance._MARKET_TYPES[board]
    html = _market_html([_quote(i) for i in range(18)], board_type=board)
    meta = {"canonicalName": "DAY_GAINERS", "start": 0, "count": 18, "total": 18, **override}
    payload = json.dumps({"body": json.dumps({"finance": {"result": [meta]}})})
    html += f'<script data-sveltekit-fetched data-url="/v1/finance/screener/predefined/saved">{payload}</script>'
    result = yahoo_finance._parse_market_table(html, board, heading, tab)
    assert len(result) == (0 if override else 18)
    dirty = html.replace("fulldayChangePercent", "missing", 1)
    assert not yahoo_finance._parse_market_table(dirty, board, heading, tab)
