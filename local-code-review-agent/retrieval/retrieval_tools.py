from typing import Dict, Any

from config import MAX_RESULTS_PER_TOOL, MAX_WINDOW_LINES
from core.code_index import CodeIndex
from core.vector_store import search_similar_code


class RetrievalTools:
    def __init__(self, code_index: CodeIndex):
        self.code_index = code_index

    def get_file_outline(self, file_path: str) -> Dict[str, Any]:
        """
        Returns file outline + exact symbol keys.
        Does not return full file content.
        """
        outline = self.code_index.get_file_outline(file_path)

        if not outline:
            return {
                "status": "not_found",
                "file_path": file_path,
                "message": "File outline not found.",
            }

        symbols = self.code_index.list_symbols_for_file(file_path)

        return {
            "status": "ok",
            "file_path": file_path,
            "language": outline.get("language"),
            "imports": outline.get("imports", []),
            "symbols": symbols,
        }

    def get_symbol(self, symbol_key: str) -> Dict[str, Any]:
        """
        Returns exact symbol chunk.
        """
        symbol = self.code_index.get_symbol(symbol_key)

        if not symbol:
            return {
                "status": "not_found",
                "symbol_key": symbol_key,
                "message": "Symbol not found.",
            }

        return {
            "status": "ok",
            "symbol_key": symbol_key,
            "file_path": symbol["file_path"],
            "language": symbol["language"],
            "chunk_type": symbol["chunk_type"],
            "symbol_name": symbol["symbol_name"],
            "qualified_name": symbol["qualified_name"],
            "start_line": symbol["start_line"],
            "end_line": symbol["end_line"],
            "code": symbol["text"],
        }

    def find_candidate_references(
        self,
        symbol_key: str,
        limit: int = MAX_RESULTS_PER_TOOL,
    ) -> Dict[str, Any]:
        """
        Deterministic candidate reference search.
        No vector fallback here.
        This is not true LSP-level reference search.
        """
        symbol = self.code_index.get_symbol(symbol_key)

        if not symbol:
            return {
                "status": "not_found",
                "symbol_key": symbol_key,
                "results": [],
            }

        qualified_name = symbol.get("qualified_name") or ""
        symbol_name = symbol.get("symbol_name") or ""

        search_terms = []

        if qualified_name:
            search_terms.append(qualified_name)

        if symbol_name and symbol_name not in search_terms:
            search_terms.append(symbol_name)

        results = []
        seen_chunk_ids = set()

        for term in search_terms:
            matches = self.code_index.search_chunks_by_text(
                query=term,
                limit=limit * 4,
            )

            for match in matches:
                # skip same chunk
                if match["chunk_id"] == symbol["chunk_id"]:
                    continue

                # skip broad file chunks
                if match["chunk_type"] == "file":
                    continue

                # skip parent class chunk from same file
                if (
                    match["file_path"] == symbol["file_path"]
                    and match["chunk_type"] == "class"
                ):
                    continue

                if match["chunk_id"] in seen_chunk_ids:
                    continue

                seen_chunk_ids.add(match["chunk_id"])

                results.append({
                    "chunk_id": match["chunk_id"],
                    "file_path": match["file_path"],
                    "language": match["language"],
                    "symbol_key": match["symbol_key"],
                    "chunk_type": match["chunk_type"],
                    "symbol_name": match["symbol_name"],
                    "qualified_name": match["qualified_name"],
                    "start_line": match["start_line"],
                    "end_line": match["end_line"],
                    "match_reason": f"deterministic text match: {term}",
                    "code": match["text"],
                })

                if len(results) >= limit:
                    break

            if len(results) >= limit:
                break

        return {
            "status": "ok",
            "reference_type": "candidate_references",
            "symbol_key": symbol_key,
            "results": results,
        }

    def find_related_tests(
        self,
        file_path: str,
        limit: int = MAX_RESULTS_PER_TOOL,
    ) -> Dict[str, Any]:
        """
        Finds test chunks related to a source file.
        Heuristic:
        user_service.py -> test_user_service.py / user_service_test.py
        """
        normalized_file = file_path.replace("\\", "/")
        file_name = normalized_file.split("/")[-1]
        base_name = file_name.rsplit(".", 1)[0].lower()

        matches = self.code_index.search_chunks_by_file_path_text(
            query=base_name,
            limit=limit * 5,
        )

        results = []
        seen_chunk_ids = set()

        for match in matches:
            normalized_path = match["file_path"].replace("\\", "/").lower()

            is_test_path = (
                "/test" in normalized_path
                or "/tests" in normalized_path
                or "test_" in normalized_path
                or "_test" in normalized_path
                or ".spec." in normalized_path
            )

            if not is_test_path:
                continue

            if match["chunk_type"] == "file":
                continue

            if match["chunk_id"] in seen_chunk_ids:
                continue

            seen_chunk_ids.add(match["chunk_id"])

            results.append({
                "chunk_id": match["chunk_id"],
                "file_path": match["file_path"],
                "language": match["language"],
                "symbol_key": match["symbol_key"],
                "chunk_type": match["chunk_type"],
                "symbol_name": match["symbol_name"],
                "qualified_name": match["qualified_name"],
                "start_line": match["start_line"],
                "end_line": match["end_line"],
                "match_reason": f"test file path match: {base_name}",
                "code": match["text"],
            })

            if len(results) >= limit:
                break

        return {
            "status": "ok",
            "file_path": file_path,
            "results": results,
        }

    def search_code_chunks(
        self,
        query: str,
        limit: int = MAX_RESULTS_PER_TOOL,
    ) -> Dict[str, Any]:
        """
        Semantic vector search.
        Separate from deterministic reference search.
        """
        docs = search_similar_code(query=query, k=limit)

        results = []

        for doc in docs:
            results.append({
                "chunk_id": doc.metadata.get("chunk_id"),
                "file_path": doc.metadata.get("file_path"),
                "language": doc.metadata.get("language"),
                "symbol_key": doc.metadata.get("symbol_key"),
                "chunk_type": doc.metadata.get("chunk_type"),
                "symbol_name": doc.metadata.get("symbol_name"),
                "qualified_name": doc.metadata.get("qualified_name"),
                "start_line": doc.metadata.get("start_line"),
                "end_line": doc.metadata.get("end_line"),
                "match_reason": "vector_search",
                "code": doc.page_content,
            })

        return {
            "status": "ok",
            "query": query,
            "results": results,
        }

    def get_file_window(
        self,
        file_path: str,
        start_line: int,
        end_line: int,
    ) -> Dict[str, Any]:
        """
        Returns bounded file line window.
        Never returns full large files.
        """
        if end_line < start_line:
            return {
                "status": "error",
                "message": "end_line cannot be smaller than start_line.",
            }

        requested_lines = end_line - start_line + 1

        if requested_lines > MAX_WINDOW_LINES:
            return {
                "status": "rejected",
                "message": f"Requested {requested_lines} lines. Max allowed is {MAX_WINDOW_LINES}.",
                "suggestion": "Use get_file_outline or get_symbol instead.",
            }

        file_data = self.code_index.get_file_content(file_path)

        if not file_data:
            return {
                "status": "not_found",
                "file_path": file_path,
                "message": "File not found.",
            }

        lines = file_data["content"].splitlines()
        selected = lines[start_line - 1:end_line]

        return {
            "status": "ok",
            "file_path": file_path,
            "language": file_data["language"],
            "start_line": start_line,
            "end_line": end_line,
            "code": "\n".join(selected),
        }