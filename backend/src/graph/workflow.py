from langgraph.graph import END, START, StateGraph

from src.graph.state import MessagesState
from src.graph.nodes.agentNode import agent_node

builder = StateGraph(MessagesState)
builder.add_node('agent', agent_node)
# builder.add_node('pg', pg_node)
# builder.add_edge(START, 'pg')
builder.add_edge(START, 'agent')
builder.add_edge('agent', END)
