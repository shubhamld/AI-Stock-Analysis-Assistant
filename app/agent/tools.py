import time
import yfinance as yf
from langchain.tools import tool
from app.logger import logger


@tool("get_stock_price", description="A function that returns the current stock price based on a ticker symbol.")
def get_stock_price(ticker: str) -> str:
    logger.info("Tool entry: get_stock_price", extra={"ticker": ticker})
    start = time.time()
    try:
        stock = yf.Ticker(ticker)
        history = stock.history()
        if history.empty or "Close" not in history.columns:
            result = f"No price data found for ticker '{ticker}'. It may be invalid or delisted."
        else:
            result = str(history["Close"].iloc[-1])
        logger.info("Tool exit: get_stock_price", extra={"ticker": ticker, "duration_ms": round((time.time() - start) * 1000), "success": True})
        return result
    except Exception as e:
        logger.error("Tool error: get_stock_price", extra={"ticker": ticker, "error": str(e), "duration_ms": round((time.time() - start) * 1000)})
        return f"Error fetching price for '{ticker}': {str(e)}"


@tool("get_historical_stock_price", description="A function that returns the stock price over time based on a ticker symbol and a start and end date.")
def get_historical_stock_price(ticker: str, start_date: str, end_date: str) -> str:
    logger.info("Tool entry: get_historical_stock_price", extra={"ticker": ticker, "start_date": start_date, "end_date": end_date})
    start = time.time()
    try:
        stock = yf.Ticker(ticker)
        history = stock.history(start=start_date, end=end_date)
        if history.empty:
            result = f"No historical data found for ticker '{ticker}' between {start_date} and {end_date}."
        else:
            result = str(history.to_dict())
        logger.info("Tool exit: get_historical_stock_price", extra={"ticker": ticker, "duration_ms": round((time.time() - start) * 1000), "success": True})
        return result
    except Exception as e:
        logger.error("Tool error: get_historical_stock_price", extra={"ticker": ticker, "error": str(e), "duration_ms": round((time.time() - start) * 1000)})
        return f"Error fetching historical price for '{ticker}': {str(e)}"


@tool("get_balance_sheet", description="A function that returns the balance sheet based on a ticker symbol.")
def get_balance_sheet(ticker: str) -> str:
    logger.info("Tool entry: get_balance_sheet", extra={"ticker": ticker})
    start = time.time()
    try:
        stock = yf.Ticker(ticker)
        if stock.balance_sheet is None or stock.balance_sheet.empty:
            result = f"No balance sheet data found for ticker '{ticker}'."
        else:
            result = str(stock.balance_sheet.to_dict())
        logger.info("Tool exit: get_balance_sheet", extra={"ticker": ticker, "duration_ms": round((time.time() - start) * 1000), "success": True})
        return result
    except Exception as e:
        logger.error("Tool error: get_balance_sheet", extra={"ticker": ticker, "error": str(e), "duration_ms": round((time.time() - start) * 1000)})
        return f"Error fetching balance sheet for '{ticker}': {str(e)}"


@tool("get_stock_news", description="A function that returns news based on a ticker symbol.")
def get_stock_news(ticker: str) -> str:
    logger.info("Tool entry: get_stock_news", extra={"ticker": ticker})
    start = time.time()
    try:
        stock = yf.Ticker(ticker)
        news = stock.news
        if not news:
            result = f"No news found for ticker '{ticker}'."
        else:
            result = str(news)
        logger.info("Tool exit: get_stock_news", extra={"ticker": ticker, "duration_ms": round((time.time() - start) * 1000), "success": True})
        return result
    except Exception as e:
        logger.error("Tool error: get_stock_news", extra={"ticker": ticker, "error": str(e), "duration_ms": round((time.time() - start) * 1000)})
        return f"Error fetching news for '{ticker}': {str(e)}"
