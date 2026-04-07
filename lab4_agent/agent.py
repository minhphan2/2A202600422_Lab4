from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from tools import search_flights, search_hotels, calculate_budget
from dotenv import load_dotenv
import logging

load_dotenv(override=True)
#doc sys prompt

logger = logging.getLogger("TravelAgent")
logger.setLevel(logging.INFO)

formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

# Ghi vào file
file_handler = logging.FileHandler('app.log', encoding='utf-8')
file_handler.setFormatter(formatter)

if not logger.handlers:
    logger.addHandler(file_handler)


with open("system_prompt.txt", "r", encoding="utf-8") as f:
    system_prompt = f.read()

class AgentState(TypedDict):
    messages: Annotated[list[SystemMessage], add_messages]


tools = [search_flights, search_hotels, calculate_budget]

llm = ChatOpenAI(model_name="gpt-4.1-mini", temperature=0)

llm_with_tools = llm.bind_tools(tools)

#node
def agent_node(state: AgentState):
    messages = state["messages"]
    if not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=system_prompt)] + messages
    
    
    response = llm_with_tools.invoke(messages)

    if response.tool_calls:
        for tc in response.tool_calls:
            print(f"Đang gọi tool: {tc['name']}({tc['args']})")
            logger.info(f"Đang gọi tool: {tc['name']}({tc['args']})")
    else:
        print(f"Trả lời trực tiếp")
        logger.info(f"Trả lời trực tiếp")
        
    return {"messages": [response]}


#Build graph
builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
tool_node = ToolNode(tools)
builder.add_node("tools", tool_node)

# TODO: Sinh viên khai báo edges
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")

graph = builder.compile()

if __name__ == "__main__":
    print("="*60)
    print("Trợ lí du lịch TravelBuddy - Sẵn sàng phục vụ")
    print("="*60)
    print("Nhập 'exit' để thoát")
    print("="*60)

    while True:
        user_input = input("Bạn: ").strip()
        if user_input.lower() == "exit":
            break
        
        logger.info(f"Người dùng nhập: {user_input}")
        
        print("\nThinking...")
        result = graph.invoke({"messages": [("human", user_input)]})
        final=result["messages"][-1]
        print(f"\nTravelBuddy: {final.content}")
        
        logger.info(f"Agent phản hồi: {final.content}")