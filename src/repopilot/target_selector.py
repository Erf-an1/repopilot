import re

from repopilot.context import RepositoryContext


class TargetSelector:
    def select_target(
        self,
        context: RepositoryContext,
        user_request: str,
    ) -> dict | None:
        if not isinstance(user_request, str) or not user_request.strip():
            raise ValueError("User request cannot be empty.")

        candidates = self._collect_candidates(context)

        if not candidates:
            return None

        request_words = self._tokenize(user_request)

        scored_candidates = []

        for candidate in candidates:
            name = candidate["name"]
            name_words = self._tokenize(name)

            score = 0

            if name.lower() in user_request.lower():
                score += 10

            matching_words = set(name_words) & set(request_words)
            score += len(matching_words) * 3

            if score > 0:
                scored_candidates.append((score, candidate))

        if not scored_candidates:
            return None

        scored_candidates.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        highest_score = scored_candidates[0][0]

        best_candidates = [
            candidate
            for score, candidate in scored_candidates
            if score == highest_score
        ]

        if len(best_candidates) > 1:
            return None

        return best_candidates[0]

    def _collect_candidates(
        self,
        context: RepositoryContext,
    ) -> list[dict]:
        candidates = []

        for file_path, analysis in context.analysis.items():
            for function in analysis.get("functions", []):
                candidates.append({
                    "name": function["name"],
                    "type": "function",
                    "file": file_path,
                    "metadata": function,
                })

            for class_info in analysis.get("classes", []):
                candidates.append({
                    "name": class_info["name"],
                    "type": "class",
                    "file": file_path,
                    "metadata": class_info,
                })

        return candidates

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())