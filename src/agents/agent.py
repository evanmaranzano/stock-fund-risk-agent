"""
股票基金每日风险评估智能体
使用联网搜索获取最新数据，输出结构化风险评估报告
"""
import os
import json
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState
from coze_coding_utils.runtime_ctx.context import default_headers
from storage.memory.memory_saver import get_memory_saver

# 配置文件路径
LLM_CONFIG = "config/agent_llm_config.json"


class AgentState(MessagesState):
    """Agent 状态，包含消息历史"""
    pass


def build_agent(ctx=None):
    """
    构建股票基金风险评估智能体

    Args:
        ctx: 请求上下文，用于链路追踪

    Returns:
        配置好的 Agent 实例
    """
    workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
    config_path = os.path.join(workspace_path, LLM_CONFIG)

    # 读取配置文件
    with open(config_path, 'r', encoding='utf-8') as f:
        cfg = json.load(f)

    # 获取 API 凭证
    api_key = os.getenv("COZE_WORKLOAD_IDENTITY_API_KEY")
    base_url = os.getenv("COZE_INTEGRATION_MODEL_BASE_URL")

    # 初始化 LLM
    llm = ChatOpenAI(
        model=cfg['config'].get("model"),
        api_key=api_key,
        base_url=base_url,
        temperature=cfg['config'].get('temperature', 0.7),
        streaming=True,
        timeout=cfg['config'].get('timeout', 600),
        extra_body={
            "thinking": {
                "type": cfg['config'].get('thinking', 'disabled')
            }
        },
        default_headers=default_headers(ctx) if ctx else {}
    )

    # 导入工具
    from tools.stock_search_tool import (
        stock_search,
        search_stock_candidates,
        get_market_overview
    )

    # 注册工具列表
    tools = [stock_search, search_stock_candidates, get_market_overview]

    # 获取 checkpointer 用于短期记忆
    checkpointer = get_memory_saver()

    # 构建 Agent
    agent = create_agent(
        model=llm,
        system_prompt=cfg.get("sp"),
        tools=tools,
        checkpointer=checkpointer,
        state_schema=AgentState,
    )

    return agent


# 导出模块
__all__ = ['build_agent', 'AgentState']
