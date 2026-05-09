import pytest
import pandas as pd
from unittest.mock import MagicMock, patch


def make_ticker_mock(close_values=None, history_empty=False, balance_sheet=None, news=None):
    mock = MagicMock()
    if history_empty:
        mock.history.return_value = pd.DataFrame()
    else:
        mock.history.return_value = pd.DataFrame({"Close": close_values or [150.0]})
    mock.balance_sheet = balance_sheet if balance_sheet is not None else pd.DataFrame({"2024": [100]})
    mock.news = news if news is not None else [{"title": "AAPL news"}]
    return mock


@patch("app.agent.tools.yf.Ticker")
def test_get_stock_price_success(mock_ticker):
    mock_ticker.return_value = make_ticker_mock(close_values=[210.5])
    from app.agent.tools import get_stock_price
    result = get_stock_price.invoke({"ticker": "AAPL"})
    assert "210.5" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_stock_price_empty_history(mock_ticker):
    mock_ticker.return_value = make_ticker_mock(history_empty=True)
    from app.agent.tools import get_stock_price
    result = get_stock_price.invoke({"ticker": "INVALID"})
    assert "No price data" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_stock_price_exception(mock_ticker):
    mock_ticker.side_effect = Exception("Network error")
    from app.agent.tools import get_stock_price
    result = get_stock_price.invoke({"ticker": "AAPL"})
    assert "Error fetching price" in result
    assert "Network error" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_historical_stock_price_success(mock_ticker):
    mock_ticker.return_value = make_ticker_mock(close_values=[200.0, 210.0])
    from app.agent.tools import get_historical_stock_price
    result = get_historical_stock_price.invoke({"ticker": "AAPL", "start_date": "2024-01-01", "end_date": "2024-01-31"})
    assert "Close" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_historical_stock_price_empty(mock_ticker):
    mock_ticker.return_value = make_ticker_mock(history_empty=True)
    from app.agent.tools import get_historical_stock_price
    result = get_historical_stock_price.invoke({"ticker": "AAPL", "start_date": "2024-01-01", "end_date": "2024-01-31"})
    assert "No historical data" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_balance_sheet_success(mock_ticker):
    mock_ticker.return_value = make_ticker_mock()
    from app.agent.tools import get_balance_sheet
    result = get_balance_sheet.invoke({"ticker": "AAPL"})
    assert "2024" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_balance_sheet_empty(mock_ticker):
    m = make_ticker_mock()
    m.balance_sheet = pd.DataFrame()
    mock_ticker.return_value = m
    from app.agent.tools import get_balance_sheet
    result = get_balance_sheet.invoke({"ticker": "AAPL"})
    assert "No balance sheet" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_balance_sheet_exception(mock_ticker):
    mock_ticker.side_effect = Exception("API error")
    from app.agent.tools import get_balance_sheet
    result = get_balance_sheet.invoke({"ticker": "AAPL"})
    assert "Error fetching balance sheet" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_stock_news_success(mock_ticker):
    mock_ticker.return_value = make_ticker_mock(news=[{"title": "AAPL hits record"}])
    from app.agent.tools import get_stock_news
    result = get_stock_news.invoke({"ticker": "AAPL"})
    assert "AAPL hits record" in result


@patch("app.agent.tools.yf.Ticker")
def test_get_stock_news_empty(mock_ticker):
    m = make_ticker_mock()
    m.news = []
    mock_ticker.return_value = m
    from app.agent.tools import get_stock_news
    result = get_stock_news.invoke({"ticker": "AAPL"})
    assert "No news" in result
