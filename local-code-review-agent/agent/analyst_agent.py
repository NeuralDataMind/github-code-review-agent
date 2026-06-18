from typing import Any, Dict, List

from dotenv import load_dotenv
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate

from agent.models import AnalystResponse
from agent.llm_router import invoke_with_fallback

load_dotenv()


def format_context_items(context_items: List[Dict[str, Any]]) -> str:
    formatted = []

    for index, item in enumerate(context_items, start=1):
        formatted.append(
            f"""
[CONTEXT {index}]
Source: {item.get("source", "unknown")}
File: {item.get("file_path")}
Language: {item.get("language")}
Symbol: {item.get("qualified_name") or item.get("symbol_name") or item.get("symbol")}
Chunk Type: {item.get("chunk_type")}
Lines: {item.get("start_line")} - {item.get("end_line")}

Code:
```text
{item.get("code") or item.get("text") or ""}
```
"""
        )
    return "\n".join(formatted)


def analyze_code(
    target_symbol_key: str,
    target_code: str,
    context_items: List[Dict[str, Any]],
    tool_budget_remaining: int,
    force_final: bool = False,
) -> AnalystResponse:
    """
    Calls the Analyst Agent.
    It must return:
    - action='call_tool'
    - or action='final_report'
    """
    parser = PydanticOutputParser(pydantic_object=AnalystResponse)

    context_text = format_context_items(context_items)

    if force_final:
        mode_instruction = (
            "Tool budget is exhausted.\n"
            "You are NOT allowed to request more tools.\n"
            "You must return action=\"final_report\" using only the available context.\n"
            "If evidence is insufficient, return bugs_found=false or use low confidence."
        )
    else:
        mode_instruction = (
            f"You may request more context only if it is truly necessary.\n"
            f"Tool calls remaining: {tool_budget_remaining}\n\n"
            "If current context is enough, return action=\"final_report\".\n"
            "If exactly one missing context item is needed, return action=\"call_tool\"."
        )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
You are a strict code analysis agent.
Your job:

Analyze target code for real bugs.
Use provided context only.
Do not invent files, functions, or behavior.
Do not report style issues.
Do not report vague possibilities unless evidence supports them.
Prefer concrete runtime bugs, wrong behavior, missing checks, bad assumptions, and failing test expectations.
You must output JSON only.
Every issue must include category, severity, confidence, action, issue_type, title, explanation, evidence, impact, suggested_fix, and false_positive_risk.
Evidence must quote or summarize actual code/context.
If there is not enough evidence, lower confidence or do not report.
The summary must match the actual issue severities. Do not call an issue "critical" in the summary unless its severity field is "critical".
Use action="block" only when severity="critical".
For severity="high", use action="report" unless it is security-critical or data-loss.
For severity="medium", prefer action="suggest" unless the issue has direct exploit evidence.
{format_instructions}
Allowed tools:

get_file_outline(file_path)
get_symbol(symbol_key)
find_candidate_references(symbol_key, limit)
find_related_tests(file_path, limit)
search_code_chunks(query, limit)
get_file_window(file_path, start_line, end_line)
Rules:

If requesting a tool, request exactly one tool.
Use exact symbol_key when available.
Never ask for entire repo or whole folder.
Do not use search_code_chunks to find references.
Use find_candidate_references for structural candidate references.
"""
        ),
        (
            "human",
            """
{mode_instruction}
Target symbol key:
{target_symbol_key}
Target code:

{target_code}
Available context:
{context_text}
"""
        ),
    ])
    
    final_prompt = prompt.invoke({
        "format_instructions": parser.get_format_instructions(),
        "mode_instruction": mode_instruction,
        "target_symbol_key": target_symbol_key,
        "target_code": target_code,
        "context_text": context_text,
    })

    try:
        response_text = invoke_with_fallback(final_prompt)
        return parser.parse(response_text)
    except Exception as e:
        return AnalystResponse(
            action="final_report",
            bugs_found=False,
            issues=[],
            summary=f"LLM/router/parser failed: {e}",
        )
