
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

        # Detect explicitly mentioned Python files.
        mentioned_files = re.findall(
            r"(?<![\w.-])[\w./\\-]+\.py\b",
            user_request,
            re.IGNORECASE,
        )

        if mentioned_files:
            normalized_files = {
                path.replace("\\", "/").strip("./").lower()
                for path in mentioned_files
            }

            matching_candidates = [
                candidate
                for candidate in candidates
                if candidate["file"].replace("\\", "/").strip("./").lower()
                in normalized_files
            ]

            # Also allow a unique filename match when only its basename is given.
            if not matching_candidates:
                basenames = {
                    path.rsplit("/", 1)[-1]
                    for path in normalized_files
                }

                matching_candidates = [
                    candidate
                    for candidate in candidates
                    if candidate["file"].replace("\\", "/").split("/")[-1].lower()
                    in basenames
                ]

            if not matching_candidates:
                return None

            candidates = matching_candidates

        request_words = self._tokenize(user_request)
        scored_candidates = []

        for candidate in candidates:
            name_words = self._tokenize(candidate["name"])
            matching_words = set(name_words) & set(request_words)

            if not matching_words:
                continue

            if len(name_words) > 1 and not set(name_words).issubset(
                set(request_words)
            ):
                continue

            score = len(matching_words) * 3

            if self._contains_phrase(request_words, name_words):
                score += 10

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
        return re.findall(r"[a-zA-Z0-9]+", text.lower())

    @staticmethod
    def _contains_phrase(
        request_words: list[str],
        name_words: list[str],
    ) -> bool:
        if not name_words or len(name_words) > len(request_words):
            return False

        for index in range(len(request_words) - len(name_words) + 1):
            if request_words[index:index + len(name_words)] == name_words:
                return True

        return False
