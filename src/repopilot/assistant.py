
import re
import ast

from repopilot.context import RepositoryContext, analyze_repository
from repopilot.context_selector import (
    select_function,
    select_class,
    extract_code,
    select_called_functions,
    select_calling_functions,
)
from repopilot.prompt_builder import build_prompt
from repopilot.providers.base import AIProvider
from repopilot.code_proposal import CodeChangeProposal
from repopilot.target_selector import TargetSelector
from pathlib import Path
from repopilot.change_applier import ChangeApplier

class RepoPilotAssistant:
    def __init__(self, provider: AIProvider):
        self.provider = provider
        self.pending_change = None

    def _extract_import_context(self, context, relative_path):
        file_path = context.project_path / relative_path

        try:
            source = file_path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (OSError, SyntaxError, UnicodeDecodeError):
            return ""

        imports = []

        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                import_code = ast.get_source_segment(source, node)

                if import_code:
                    imports.append(import_code)

        return "\n".join(imports)

    def _name_matches_request(
        self,
        name: str,
        user_request: str,
    ) -> bool:
        pattern = rf"\b{re.escape(name)}\b"
        return re.search(pattern, user_request, re.IGNORECASE) is not None

    def _collect_class_names(self, classes: list[dict]) -> list[str]:
        names = []

        for class_info in classes:
            names.append(class_info["name"])
            names.extend(
                self._collect_class_names(
                    class_info.get("classes", [])
                )
            )

        return names

    def _collect_function_names(
        self,
        analysis: dict,
    ) -> list[str]:
        names = []

        for function in analysis.get("functions", []):
            names.append(function["name"])

        def collect_methods(classes: list[dict]):
            for class_info in classes:
                for method in class_info.get("methods", []):
                    names.append(method["name"])

                collect_methods(class_info.get("classes", []))

        collect_methods(analysis.get("classes", []))

        return names

    def _collect_methods_from_class(
        self,
        classes: list[dict],
        class_name: str,
        method_name: str,
    ) -> list[tuple[dict, dict]]:
        matches = []

        for class_info in classes:
            if class_info["name"] == class_name:
                for method in class_info.get("methods", []):
                    if method["name"] == method_name:
                        matches.append((class_info, method))

            matches.extend(
                self._collect_methods_from_class(
                    class_info.get("classes", []),
                    class_name,
                    method_name,
                )
            )

        return matches

    def _select_context(self, context, user_request):
        caller_intent = re.search(
            r"\b(call(?:s|ed|ing)?|callers?|used\s+by|where\s+used|"
            r"references?|referenced\s+by|who\s+uses|who\s+calls)\b",
            user_request,
            re.IGNORECASE,
        )

        # Handle qualified requests such as User.save
        qualified_match = re.search(
            r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)\b",
            user_request,
        )

        if qualified_match and not caller_intent:
            class_name = qualified_match.group(1)
            method_name = qualified_match.group(2)

            available_class_names = set()

            for analysis in context.analysis.values():
                available_class_names.update(
                    self._collect_class_names(
                        analysis.get("classes", [])
                    )
                )

            if class_name not in available_class_names:
                qualified_match = None

        if qualified_match and not caller_intent:
            selected_parts = []

            for relative_path, analysis in context.analysis.items():
                matches = self._collect_methods_from_class(
                    analysis.get("classes", []),
                    class_name,
                    method_name,
                )

                for class_info, method in matches:
                    code = extract_code(
                        context.project_path / relative_path,
                        class_info["line"],
                        class_info["end_line"],
                    )

                    selected_parts.append(
                        f"File: {relative_path}\n"
                        f"Class: {class_name}\n"
                        f"Method: {method_name}\n"
                        f"Code:\n{code}"
                    )

            if selected_parts:
                return "\n\n".join(selected_parts)

            return (
                f"Requested method '{class_name}.{method_name}' "
                "was not found in the analyzed repository."
            )

        selected_parts = []
        matched_function_names = set()
        matched_class_names = set()

        function_intent = re.search(
            r"\b(function|functions|method|methods)\b",
            user_request,
            re.IGNORECASE,
        )

        class_intent = re.search(
            r"\b(class|classes)\b",
            user_request,
            re.IGNORECASE,
        )

        for analysis in context.analysis.values():
            if not class_intent:
                for name in self._collect_function_names(analysis):
                    if self._name_matches_request(name, user_request):
                        matched_function_names.add(name)

            if not function_intent:
                for name in self._collect_class_names(
                    analysis.get("classes", [])
                ):
                    if self._name_matches_request(name, user_request):
                        matched_class_names.add(name)

        for name in sorted(matched_function_names):
            matches = select_function(context, name)

            for match in matches:
                selected_parts.append(
                    f"File: {match['file']}\n"
                    f"Function: {name}\n"
                    f"Code:\n{match['code']}"
                )

                dependencies = select_called_functions(
                    context=context,
                    selected_function=match,
                )

                for dependency in dependencies:
                    selected_parts.append(
                        f"File: {dependency['file']}\n"
                        f"Related function: "
                        f"{dependency['function']['name']}\n"
                        f"Code:\n{dependency['code']}"
                    )

                if caller_intent:
                    callers = select_calling_functions(
                        context=context,
                        selected_function=match,
                    )

                    for caller in callers:
                        caller_function = caller["function"]
                        caller_class = caller.get("class")

                        if caller_class:
                            caller_description = (
                                f"Class: {caller_class['name']}\n"
                                f"Method: {caller_function['name']}"
                            )
                        else:
                            caller_description = (
                                f"Function: {caller_function['name']}"
                            )

                        selected_parts.append(
                            f"File: {caller['file']}\n"
                            f"{caller_description}\n"
                            f"Direct caller of: {name}\n"
                            f"Code:\n{caller['code']}"
                        )
        for name in sorted(matched_class_names):
            matches = select_class(context, name)

            for match in matches:
                selected_parts.append(
                    f"File: {match['file']}\n"
                    f"Class: {name}\n"
                    f"Code:\n{match['code']}"
                )

        if selected_parts:
            return "\n\n".join(selected_parts)

        symbol_match = re.search(
            r"\b(function|functions|method|methods|class|classes)"
            r"\s+([A-Za-z_]\w*)",
            user_request,
            re.IGNORECASE,
        )

        if symbol_match:
            symbol_name = symbol_match.group(2)
            return (
                f"Requested symbol '{symbol_name}' was not found "
                "in the analyzed repository."
            )

        return self._build_repository_overview(context)

    def _build_repository_overview(
        self,
        context: RepositoryContext,
    ) -> str:
        parts = ["Repository overview:"]

        if not context.analysis:
            parts.append("No Python file analysis is available.")
            return "\n".join(parts)

        for relative_path, analysis in context.analysis.items():
            parts.append(f"\nFile: {relative_path}")

            function_names = self._collect_function_names(analysis)
            class_names = self._collect_class_names(
                analysis.get("classes", [])
            )

            parts.append(
                f"Functions and methods: {', '.join(function_names) or 'None'}"
            )
            parts.append(
                f"Classes: {', '.join(class_names) or 'None'}"
            )

        return "\n".join(parts)

    def ask(self, context: RepositoryContext, user_request: str) -> str:
        if not isinstance(user_request, str):
            raise ValueError("User request must be a string.")

        if not user_request.strip():
            raise ValueError("User request cannot be empty.")

        selected_context = self._select_context(context, user_request)

        prompt = build_prompt(
            user_request=user_request,
            selected_context=selected_context,
        )

        return self.provider.generate(prompt)


    def propose_change(
        self,
        context: RepositoryContext,
        target_name: str,
        user_request: str,
    ):
        if not isinstance(target_name, str):
            raise ValueError("Target name must be a string.")

        if not target_name.strip():
            raise ValueError("Target name cannot be empty.")

        if not isinstance(user_request, str):
            raise ValueError("User request must be a string.")

        if not user_request.strip():
            raise ValueError("User request cannot be empty.")

        matches = select_function(context, target_name)

        if not matches:
            matches = select_class(context, target_name)

        if not matches:
            raise ValueError(
                f"Target '{target_name}' was not found in the repository."
            )

        if len(matches) > 1:
            raise ValueError(
                f"Target '{target_name}' is ambiguous. "
                "Multiple matching definitions were found."
            )

        original_code = matches[0]["code"]
        relative_path = matches[0]["file"]

        supporting_context = self._extract_import_context(
            context,
            relative_path,
        )

        proposal = CodeChangeProposal(self.provider)

        return proposal.create(
            original_code=original_code,
            user_request=user_request,
            supporting_context=supporting_context,
)
    def propose_change_from_request(self, context, user_request):
        if not isinstance(user_request, str):
            raise ValueError("User request must be a string.")

        if not user_request.strip():
            raise ValueError("User request cannot be empty.")

        if self.pending_change is not None:
            raise ValueError(
                "There is already a pending change. Apply or reject it first."
            )

        selector = TargetSelector()
        target = selector.select_target(
            context=context,
            user_request=user_request,
        )

        if target is None:
            raise ValueError(
                "Could not identify a unique target for this request."
            )

        relative_path = target["file"]
        metadata = target["metadata"]

        start_line = metadata.get("line")
        end_line = metadata.get("end_line")

        if not isinstance(start_line, int) or not isinstance(end_line, int):
            raise ValueError("Target line information is missing.")

        file_path = Path(context.project_path) / relative_path

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Target file not found: {relative_path}"
            )

        # Keep the original line endings for ChangeApplier.
        original_content = file_path.read_bytes().decode("utf-8")

        lines = original_content.splitlines()
        original_code = "\n".join(
            lines[start_line - 1:end_line]
        )

        supporting_context = self._extract_import_context(
            context,
            relative_path,
        )

        proposal = CodeChangeProposal(self.provider)

        result = proposal.create(
            original_code=original_code,
            user_request=user_request,
            supporting_context=supporting_context,
        )

        self.pending_change = {
            "project_path": str(Path(context.project_path).resolve()),
            "file_path": relative_path,
            "original_content": original_content,
            "modified_target": result.modified_code,
            "start_line": start_line,
            "end_line": end_line,
        }

        return result
    def apply_pending_change(self, context):
        if self.pending_change is None:
            raise ValueError("There is no pending change to apply.")

        change = self.pending_change
        current_project_path = str(Path(context.project_path).resolve())

        if change["project_path"] != current_project_path:
            raise ValueError(
                "Cannot apply a pending change to a different repository."
            )
        applier = ChangeApplier(context.project_path)

        applier.apply(
            file_path=change["file_path"],
            original_content=change["original_content"],
            modified_target=change["modified_target"],
            start_line=change["start_line"],
            end_line=change["end_line"],
        )

        self.pending_change = None
        # Refresh repository analysis after applying the change.
        updated_context = analyze_repository(context.project_path)

        context.files = updated_context.files
        context.analysis = updated_context.analysis
        context.dependencies = updated_context.dependencies
        context.cycles = updated_context.cycles
        context.errors = updated_context.errors
        return change["file_path"]


    def reject_pending_change(self):
        if self.pending_change is None:
            raise ValueError("There is no pending change to reject.")

        self.pending_change = None