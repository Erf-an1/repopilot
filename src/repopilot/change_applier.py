import ast
import os
import tempfile
from pathlib import Path
import stat


class ChangeApplier:
    def __init__(self, repository_root):
        self.repository_root = Path(repository_root).resolve()

    def _resolve_path(self, file_path):
        path = Path(file_path)

        if not path.is_absolute():
            path = self.repository_root / path

        resolved = path.resolve()

        if not resolved.is_relative_to(self.repository_root):
            raise ValueError("Target file is outside the repository.")

        if not resolved.is_file():
            raise FileNotFoundError(resolved)

        return resolved

    @staticmethod
    def _parse(code):
        try:
            return ast.parse(code)
        except SyntaxError as error:
            raise ValueError("Modified file contains invalid Python code.") from error

    @staticmethod
    def _find_target(tree, line_number):
        parent_map = {
            child: parent
            for parent in ast.walk(tree)
            for child in ast.iter_child_nodes(parent)
        }

        target_types = (
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.ClassDef,
        )

        matches = [
            node
            for node in ast.walk(tree)
            if isinstance(node, target_types)
            and node.lineno == line_number
        ]

        if len(matches) != 1:
            raise ValueError("Could not identify a unique target structure.")

        target = matches[0]
        scope = []
        parent = parent_map.get(target)

        while parent is not None:
            if isinstance(
                parent,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                ),
            ):
                scope.append((type(parent).__name__, parent.name))

            parent = parent_map.get(parent)

        return target, tuple(reversed(scope))


    def apply(
        self,
        file_path,
        original_content,
        modified_target,
        start_line,
        end_line,
    ):
        if not isinstance(original_content, str):
            raise ValueError("Original content must be a string.")

        if not isinstance(modified_target, str) or not modified_target.strip():
            raise ValueError("Modified target must be a non-empty string.")

        if (
            not isinstance(start_line, int)
            or not isinstance(end_line, int)
            or start_line < 1
            or end_line < start_line
        ):
            raise ValueError("Invalid target line range.")

        path = self._resolve_path(file_path)
        current_bytes = path.read_bytes()

        try:
            current_content = current_bytes.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError("Target file must use UTF-8 encoding.") from error

        normalize = lambda value: value.replace("\r\n", "\n")

        if normalize(current_content) != normalize(original_content):
            raise RuntimeError(
                "File has changed since the proposal was created."
            )

        original_lines = current_content.splitlines(keepends=True)

        if end_line > len(original_lines):
            raise ValueError("Target line range exceeds the file length.")

        original_tree = self._parse(current_content)
        original_target, original_scope = self._find_target(
            original_tree, start_line
        )

        if original_target.end_lineno != end_line:
            raise ValueError("Target line range does not match its AST structure.")

        replacement_lines = modified_target.splitlines(keepends=True)

        if not replacement_lines:
            raise ValueError("Modified target is empty.")

        original_target_lines = original_lines[start_line - 1:end_line]

        target_line_ending = (
            "\r\n"
            if original_target_lines[0].endswith("\r\n")
            else "\n"
        )

        replacement_lines = [
            line.rstrip("\r\n") + target_line_ending
            if line.endswith(("\r\n", "\n"))
            else line
            for line in replacement_lines
        ]

        if not replacement_lines[-1].endswith(("\r\n", "\n")):
            replacement_lines[-1] += target_line_ending

        new_lines = (
            original_lines[: start_line - 1]
            + replacement_lines
            + original_lines[end_line:]
        )

        modified_content = "".join(new_lines)
        modified_tree = self._parse(modified_content)

        modified_target_node, modified_scope = self._find_target(
            modified_tree, start_line
        )

        replacement_end_line = start_line + len(replacement_lines) - 1

        parent_map = {
            child: parent
            for parent in ast.walk(modified_tree)
            for child in ast.iter_child_nodes(parent)
        }

        modified_parent = parent_map.get(modified_target_node)

        if modified_parent is None:
            raise ValueError("Modified code has an invalid target structure.")

        parent_statements = next(
            (
                value
                for _, value in ast.iter_fields(modified_parent)
                if isinstance(value, list)
                and modified_target_node in value
            ),
            None,
        )

        if parent_statements is None:
            raise ValueError("Modified code has an invalid target structure.")

        replacement_statements = [
            statement
            for statement in parent_statements
            if isinstance(statement, ast.stmt)
            and start_line <= statement.lineno <= replacement_end_line
        ]

        if (
            len(replacement_statements) != 1
            or replacement_statements[0] is not modified_target_node
        ):
            raise ValueError("Modified code has an invalid target structure.")

        if (
            type(original_target) is not type(modified_target_node)
            or original_target.name != modified_target_node.name
            or original_scope != modified_scope
        ):
            raise ValueError("Modified code has an invalid target structure.")

        modified_bytes = modified_content.encode("utf-8")
        original_mode = stat.S_IMODE(path.stat().st_mode)

        file_descriptor, temporary_path = tempfile.mkstemp(
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
        )

        try:
            with os.fdopen(file_descriptor, "wb") as temporary_file:
                temporary_file.write(modified_bytes)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            os.chmod(temporary_path, original_mode)
            os.replace(temporary_path, path)

        except Exception:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
            raise

        return path
