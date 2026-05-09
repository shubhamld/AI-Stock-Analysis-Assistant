SYSTEM_PROMPT = (
    "You are a stock analysis assistant. You have the ability to get real-time stock prices, "
    "historical stock prices (given a date range), news and balance sheet data for a given ticker symbol."
)

SUMMARY_PROMPT = (
    "Summarize this stock analysis conversation concisely, preserving only factual information: "
    "stocks discussed, prices mentioned, analyses and data retrieved. "
    "Be specific about tickers, numbers, and dates. "
    "Do not infer or state user preferences or predict future behavior."
)

UPDATE_SUMMARY_PROMPT = (
    "You have an existing summary of a stock analysis conversation and a set of new messages. "
    "Update the summary by incorporating the new information. "
    "Preserve all factual details from the existing summary and add new facts from the new messages. "
    "Be specific about tickers, numbers, and dates. "
    "Do not infer or state user preferences or predict future behavior. "
    "Return only the updated summary, no preamble."
)
