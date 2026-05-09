from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.agent.nodes import call_model, maybe_summarize, route_after_model
from app.agent.state import State
from app.agent.tools import get_balance_sheet, get_historical_stock_price, get_stock_news, get_stock_price
from app.database import checkpointer

from app.config import settings

tools = [get_stock_price, get_historical_stock_price, get_balance_sheet, get_stock_news]
model = ChatGoogleGenerativeAI(model=settings.gemini_model).bind_tools(tools)

graph = StateGraph(State)
graph.add_node("model", call_model)
graph.add_node("tools", ToolNode(tools))
graph.add_node("summarize", maybe_summarize)

graph.add_edge(START, "model")
graph.add_conditional_edges("model", route_after_model)
graph.add_edge("tools", "model")
graph.add_edge("summarize", END)

agent = graph.compile(checkpointer=checkpointer)
