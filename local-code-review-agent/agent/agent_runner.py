import json
from typing import Any, Dict, List

from agent.analyst_agent import analyze_code
from config import MAX_TOOL_CALLS
from retrieval.retrieval_tools import RetrievalTools


def tool_result_to_context_items(
    tool_name: str,
    tool_result: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Converts retrieval tool output into context items for the Analyst Agent.
    """
    context_items = []

    if tool_result.get("status") != "ok":
        return [
            {
                "source": tool_name,
                "file_path": None,
                "language": None,
                "qualified_name": None,
                "symbol_name": None,
                "chunk_type": "tool_error",
                "start_line": None,
                "end_line": None,
                "code": json.dumps(tool_result, indent=2),
            }
        ]

    if "results" in tool_result:
        for item in tool_result["results"]:
            context_items.append(
                {
                    "source": tool_name,
                    "file_path": item.get("file_path"),
                    "language": item.get("language"),
                    "qualified_name": item.get("qualified_name"),
                    "symbol_name": item.get("symbol_name"),
                    "chunk_type": item.get("chunk_type"),
                    "start_line": item.get("start_line"),
                    "end_line": item.get("end_line"),
                    "code": item.get("code"),
                }
            )

    elif "code" in tool_result:
        context_items.append(
            {
                "source": tool_name,
                "file_path": tool_result.get("file_path"),
                "language": tool_result.get("language"),
                "qualified_name": tool_result.get("qualified_name"),
                "symbol_name": tool_result.get("symbol_name"),
                "chunk_type": tool_result.get("chunk_type"),
                "start_line": tool_result.get("start_line"),
                "end_line": tool_result.get("end_line"),
                "code": tool_result.get("code"),
            }
        )

    else:
        context_items.append(
            {
                "source": tool_name,
                "file_path": tool_result.get("file_path"),
                "language": tool_result.get("language"),
                "qualified_name": None,
                "symbol_name": None,
                "chunk_type": "tool_result",
                "start_line": None,
                "end_line": None,
                "code": json.dumps(tool_result, indent=2),
            }
        )

    return context_items


def run_tool(
    tools: RetrievalTools,
    tool_name: str,
    tool_input: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Runs one allowed retrieval tool.
    """

    if tool_name == "get_file_outline":
        return tools.get_file_outline(
            file_path=tool_input["file_path"],
        )

    if tool_name == "get_symbol":
        return tools.get_symbol(
            symbol_key=tool_input["symbol_key"],
        )

    if tool_name == "find_candidate_references":
        return tools.find_candidate_references(
            symbol_key=tool_input["symbol_key"],
            limit=tool_input.get("limit", 5),
        )

    if tool_name == "find_related_tests":
        return tools.find_related_tests(
            file_path=tool_input["file_path"],
            limit=tool_input.get("limit", 5),
        )

    if tool_name == "search_code_chunks":
        return tools.search_code_chunks(
            query=tool_input["query"],
            limit=tool_input.get("limit", 5),
        )

    if tool_name == "get_file_window":
        return tools.get_file_window(
            file_path=tool_input["file_path"],
            start_line=tool_input["start_line"],
            end_line=tool_input["end_line"],
        )

    return {
        "status": "error",
        "message": f"Unknown tool: {tool_name}",
    }


def build_seed_context(
    tools: RetrievalTools,
    target_file: str,
    target_symbol_key: str,
) -> List[Dict[str, Any]]:
    """
    Builds initial context deterministically before asking the LLM.

    Source-code files can use related tests.
    Config/request files should not blindly pull tests.
    """
    context_items = []

    target_symbol = tools.get_symbol(target_symbol_key)
    target_language = target_symbol.get("language")

    refs = tools.find_candidate_references(
        symbol_key=target_symbol_key,
        limit=5,
    )

    context_items.extend(
        tool_result_to_context_items(
            tool_name="find_candidate_references",
            tool_result=refs,
        )
    )

    test_supported_languages = {
        "python",
        "javascript",
        "typescript",
        "java",
        "go",
        "rust",
        "csharp",
        "php",
        "ruby",
    }

    if target_language in test_supported_languages:
        tests = tools.find_related_tests(
            file_path=target_file,
            limit=5,
        )

        context_items.extend(
            tool_result_to_context_items(
                tool_name="find_related_tests",
                tool_result=tests,
            )
        )

    return context_items

def run_agent_analysis(
    tools: RetrievalTools,
    target_file: str,
    target_symbol_key: str,
):
    """
    Runs bounded ReAct-style analyst loop.

    It will not run forever:
    - max tool calls from config.MAX_TOOL_CALLS
    - duplicate tool calls are blocked
    - final report is forced when budget ends
    """
    target_symbol = tools.get_symbol(target_symbol_key)

    if target_symbol.get("status") != "ok":
        raise ValueError(f"Target symbol not found: {target_symbol_key}")

    target_code = target_symbol["code"]

    context_items = build_seed_context(
        tools=tools,
        target_file=target_file,
        target_symbol_key=target_symbol_key,
    )

    seen_tool_calls = set()

    for step in range(MAX_TOOL_CALLS):
        response = analyze_code(
            target_symbol_key=target_symbol_key,
            target_code=target_code,
            context_items=context_items,
            tool_budget_remaining=MAX_TOOL_CALLS - step,
            force_final=False,
        )

        if response.action == "final_report":
            return response

        if response.action == "call_tool":
            if not response.tool_request:
                break

            tool_name = response.tool_request.tool_name
            tool_input = response.tool_request.tool_input

            call_key = f"{tool_name}:{json.dumps(tool_input, sort_keys=True)}"

            if call_key in seen_tool_calls:
                break

            seen_tool_calls.add(call_key)

            tool_result = run_tool(
                tools=tools,
                tool_name=tool_name,
                tool_input=tool_input,
            )

            context_items.extend(
                tool_result_to_context_items(
                    tool_name=tool_name,
                    tool_result=tool_result,
                )
            )

    return analyze_code(
        target_symbol_key=target_symbol_key,
        target_code=target_code,
        context_items=context_items,
        tool_budget_remaining=0,
        force_final=True,
    )