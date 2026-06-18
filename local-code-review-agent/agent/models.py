from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


IssueCategory = Literal[
    "correctness",
    "security",
    "performance",
    "reliability",
    "maintainability",
]

IssueSeverity = Literal[
    "critical",
    "high",
    "medium",
    "low",
]

IssueAction = Literal[
    "block",
    "report",
    "suggest",
    "ignore",
]

FalsePositiveRisk = Literal[
    "low",
    "medium",
    "high",
]


class ToolRequest(BaseModel):
    tool_name: Literal[
        "get_file_outline",
        "get_symbol",
        "find_candidate_references",
        "find_related_tests",
        "search_code_chunks",
        "get_file_window",
    ]

    tool_input: Dict[str, Any] = Field(
        description="Arguments required by the selected tool."
    )

    reason: str = Field(
        description="Why this tool call is needed."
    )


class CodeIssue(BaseModel):
    file_path: str
    symbol: Optional[str] = None

    category: IssueCategory
    severity: IssueSeverity
    confidence: float = Field(ge=0.0, le=1.0)
    action: IssueAction

    issue_type: str
    title: str

    explanation: str
    evidence: List[str]

    impact: str
    suggested_fix: str

    false_positive_risk: FalsePositiveRisk


class AnalystResponse(BaseModel):
    action: Literal["call_tool", "final_report"]

    # Used only when action == "call_tool"
    tool_request: Optional[ToolRequest] = None

    # Used only when action == "final_report"
    bugs_found: Optional[bool] = None
    issues: Optional[List[CodeIssue]] = None
    summary: Optional[str] = None