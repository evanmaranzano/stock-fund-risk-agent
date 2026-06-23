"""
股票基金风险评估 - 联网搜索工具
使用 coze-coding-dev-sdk 进行联网搜索，获取股票/基金的最新数据
"""
from typing import Optional
from langchain.tools import tool
from coze_coding_dev_sdk import SearchClient
from coze_coding_utils.runtime_ctx.context import new_context
from coze_coding_utils.log.write_log import request_context


@tool
def stock_search(
    query: str,
    search_type: str = "stock_news",
    count: int = 10,
    time_range: Optional[str] = None
) -> str:
    """
    联网搜索股票、基金相关信息。

    Args:
        query: 搜索关键词，如股票名称、代码、基金名称等
        search_type: 搜索类型，可选值：
            - "stock_news": 股票新闻资讯（默认）
            - "stock_finance": 股票财务数据
            - "stock_quote": 股票行情数据
            - "fund_data": 基金数据
            - "fund_news": 基金新闻
            - "macro_policy": 宏观政策
        count: 返回结果数量，默认10条
        time_range: 时间范围筛选，如 "1d"(1天), "1w"(1周), "1m"(1月), "3m"(3月)

    Returns:
        搜索结果文本，包含标题、来源、摘要等信息
    """
    # 优先从请求上下文获取，保持链路透传
    ctx = request_context.get() or new_context(method="stock_search")
    client = SearchClient(ctx=ctx)

    # 根据搜索类型构建不同的查询策略
    query_map = {
        "stock_news": f"{query} 最新新闻 股票",
        "stock_finance": f"{query} 财务数据 年报 季报",
        "stock_quote": f"{query} 股价 行情 技术分析",
        "fund_data": f"{query} 基金净值 持仓 收益率",
        "fund_news": f"{query} 基金 新闻 公告",
        "macro_policy": f"{query} 政策 监管 宏观"
    }

    search_query = query_map.get(search_type, query)

    try:
        response = client.search(
            query=search_query,
            search_type="web",
            count=count,
            need_summary=True,
            time_range=time_range
        )

        if not response.web_items:
            return f"未找到关于「{query}」的相关信息（搜索类型：{search_type}）"

        # 格式化输出结果
        results = []
        results.append(f"=== 「{query}」搜索结果 ===")
        results.append(f"搜索类型: {search_type}")
        results.append(f"找到 {len(response.web_items)} 条相关结果\n")

        for i, item in enumerate(response.web_items, 1):
            results.append(f"--- 第{i}条 ---")
            results.append(f"标题: {item.title}")
            results.append(f"来源: {item.site_name or '未知来源'}")
            if item.publish_time:
                results.append(f"时间: {item.publish_time}")
            results.append(f"摘要: {item.snippet[:200] if item.snippet else '无'}")
            if item.summary:
                results.append(f"AI摘要: {item.summary[:300]}")
            results.append(f"链接: {item.url}")
            results.append("")

        return "\n".join(results)

    except Exception as e:
        return f"搜索「{query}」时发生错误: {str(e)}"


@tool
def search_stock_candidates(name: str) -> str:
    """
    搜索股票/基金的候选列表，用于模糊名称匹配。

    Args:
        name: 股票或基金的模糊名称

    Returns:
        匹配的候选列表，帮助用户确认具体标的
    """
    ctx = request_context.get() or new_context(method="search_stock_candidates")
    client = SearchClient(ctx=ctx)

    try:
        # 同时搜索股票和基金
        response = client.search(
            query=f"{name} 股票 基金 行情",
            search_type="web",
            count=15,
            need_summary=True
        )

        if not response.web_items:
            return f"未找到与「{name}」相关的股票或基金，请检查输入是否正确。"

        results = []
        results.append(f"=== 与「{name}」相关的搜索结果 ===")
        results.append("请确认您要查询的具体标的：\n")

        for i, item in enumerate(response.web_items[:10], 1):
            results.append(f"{i}. {item.title}")
            results.append(f"   来源: {item.site_name or '未知来源'}")
            results.append(f"   摘要: {item.snippet[:100] if item.snippet else '无'}")
            results.append("")

        results.append("\n请告诉我您要查询的具体标的（股票名称/代码或基金名称/代码），以及所属市场（A股/港股/美股/基金）。")

        return "\n".join(results)

    except Exception as e:
        return f"搜索「{name}」时发生错误: {str(e)}"


@tool
def get_market_overview(market: str = "A股") -> str:
    """
    获取市场概览信息。

    Args:
        market: 市场类型，可选值："A股"、"港股"、"美股"

    Returns:
        市场今日概况
    """
    ctx = request_context.get() or new_context(method="get_market_overview")
    client = SearchClient(ctx=ctx)

    try:
        query_map = {
            "A股": "A股市场 今日行情 沪深300",
            "港股": "港股市场 今日行情 恒生指数",
            "美股": "美股市场 今日行情 道琼斯"
        }

        response = client.search(
            query=query_map.get(market, "A股市场 行情"),
            search_type="web",
            count=5,
            need_summary=True,
            time_range="1d"
        )

        if not response.web_items:
            return f"未获取到{market}今日行情数据。"

        results = []
        results.append(f"=== {market}市场今日概况 ===\n")

        for item in response.web_items[:3]:
            results.append(f"【{item.title}】")
            results.append(f"摘要: {item.summary or item.snippet[:200]}")
            results.append("")

        return "\n".join(results)

    except Exception as e:
        return f"获取{market}市场概况时发生错误: {str(e)}"
