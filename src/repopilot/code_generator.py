
import ast
import re
import textwrap
import difflib

class CodeGenerator:
    def __init__(self, provider):
        self.provider = provider

    @staticmethod
    def _context_imports(supporting_context: str) -> list[str]:
        imports = []
        for line in supporting_context.splitlines():
            stripped = line.strip()
            if stripped.startswith("Suggested import:"):
                statement = stripped.partition(":")[2].strip()
                if statement.startswith(("import ", "from ")):
                    try:
                        ast.parse(statement)
                    except SyntaxError:
                        continue
                    imports.append(statement)
        return list(dict.fromkeys(imports))

    @staticmethod
    def _move_imports_into_target(code: str, required_imports: list[str]) -> str:
        """Keep only the target definition and place imports inside its function."""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return code

        target = next(
            (
                node for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ),
            None,
        )
        if target is None:
            return code

        imports = list(required_imports)
        retained_segments = []
        for node in tree.body:
            statement = ast.get_source_segment(code, node)
            if not statement:
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(statement)
            else:
                retained_segments.append(statement)

        imports = list(dict.fromkeys(imports))
        if not retained_segments:
            return code
        retained_code = "\n\n".join(retained_segments)
        if not imports:
            return retained_code

        try:
            retained_tree = ast.parse(retained_code)
        except SyntaxError:
            return code
        target = next(
            (
                node for node in retained_tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ),
            None,
        )
        if target is None:
            return retained_code
        segment = ast.get_source_segment(retained_code, target)
        if not segment:
            return retained_code

        present_imports = {
            ast.dump(node, include_attributes=False)
            for node in ast.walk(ast.parse(segment))
            if isinstance(node, (ast.Import, ast.ImportFrom))
        }
        imports = [
            statement for statement in imports
            if ast.dump(
                ast.parse(statement).body[0],
                include_attributes=False,
            ) not in present_imports
        ]
        if not imports:
            return retained_code

        if isinstance(target, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = target.body
            insert_after = 0
            if body and isinstance(body[0], ast.Expr) and isinstance(
                body[0].value, (ast.Constant,)
            ) and isinstance(getattr(body[0].value, "value", None), str):
                insert_after = body[0].end_lineno
            elif body:
                insert_after = body[0].lineno - 1

            lines = segment.splitlines()
            import_lines = [f"    {statement}" for statement in imports]
            lines[insert_after:insert_after] = import_lines
            modified_target = "\n".join(lines)
            return CodeGenerator._replace_target_segment(retained_code, target, modified_target)

        # Class-scope imports are not visible to method global-name lookup.
        # Put imports into each method that calls one of the imported names.
        class_tree = ast.parse(segment)
        import_names = set()
        for statement in imports:
            try:
                import_node = ast.parse(statement).body[0]
            except (SyntaxError, IndexError):
                continue
            if isinstance(import_node, ast.Import):
                import_names.update(
                    alias.asname or alias.name.split(".")[0]
                    for alias in import_node.names
                )
            elif isinstance(import_node, ast.ImportFrom):
                import_names.update(
                    alias.asname or alias.name
                    for alias in import_node.names
                )

        method_nodes = [
            node for node in ast.walk(class_tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        lines = segment.splitlines()
        for method in sorted(method_nodes, key=lambda item: item.lineno, reverse=True):
            used = {
                node.func.id for node in ast.walk(method)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            } & import_names
            if not used or not method.body:
                continue
            insert_after = 0
            if isinstance(method.body[0], ast.Expr) and isinstance(
                method.body[0].value, (ast.Constant,)
            ) and isinstance(getattr(method.body[0].value, "value", None), str):
                insert_after = method.body[0].end_lineno
            else:
                insert_after = method.body[0].lineno - 1
            indent = " " * (method.col_offset + 4)
            lines[insert_after:insert_after] = [
                f"{indent}{statement}" for statement in imports
            ]
        modified_target = "\n".join(lines)
        return CodeGenerator._replace_target_segment(
            retained_code, target, modified_target
        )

    @staticmethod
    def _replace_target_segment(source: str, target: ast.AST, replacement: str) -> str:
        lines = source.splitlines()
        start = target.lineno - 1
        end = target.end_lineno
        return "\n".join(lines[:start] + replacement.splitlines() + lines[end:])

    @staticmethod
    def _reject_near_miss_helper_names(code: str, supporting_context: str) -> None:
        helper_names = re.findall(
            r"Existing function:\s*([A-Za-z_]\w*)",
            supporting_context,
        )
        if not helper_names:
            return
        try:
            tree = ast.parse(textwrap.dedent(code))
        except SyntaxError:
            return
        called_names = {
            node.func.id for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        for called_name in called_names:
            if called_name in helper_names:
                continue
            close_matches = difflib.get_close_matches(
                called_name, helper_names, n=1, cutoff=0.78
            )
            if close_matches:
                raise ValueError(
                    f"Generated code calls '{called_name}', but the available "
                    f"helper is named '{close_matches[0]}'. Use the exact "
                    "identifier supplied in Supporting Context."
                )

    def _clean_response(
        self,
        response: str,
        supporting_context: str = "",
        original_code: str = "",
    ) -> str:
        """Clean generated code and preserve the target's indentation."""
        if not isinstance(response, str):
            raise ValueError("AI response must be a string.")

        lines = response.splitlines()

        while lines and not lines[0].strip():
            lines.pop(0)

        while lines and not lines[-1].strip():
            lines.pop()

        code_blocks = []
        index = 0

        while index < len(lines):
            current_line = lines[index].strip()

            if current_line.startswith("```"):
                language = current_line[3:].strip().lower()
                block_start = index + 1

                block_end = next(
                    (
                        position
                        for position in range(block_start, len(lines))
                        if lines[position].strip() == "```"
                    ),
                    None,
                )

                if block_end is None:
                    break

                if language in ("", "python", "py"):
                    code_blocks.extend(lines[block_start:block_end])

                index = block_end + 1
            else:
                index += 1

        if code_blocks:
            lines = code_blocks

        cleaned_code = textwrap.dedent("\n".join(lines)).rstrip("\n")

        if supporting_context:
            try:
                context_tree = ast.parse(supporting_context)
                generated_tree = ast.parse(cleaned_code)

                existing_imports = {
                    ast.dump(node, include_attributes=False)
                    for node in context_tree.body
                    if isinstance(node, (ast.Import, ast.ImportFrom))
                }

                lines_to_remove = set()

                for node in generated_tree.body:
                    if isinstance(node, (ast.Import, ast.ImportFrom)):
                        if ast.dump(
                            node,
                            include_attributes=False,
                        ) in existing_imports:
                            for line_number in range(
                                node.lineno,
                                node.end_lineno + 1,
                            ):
                                lines_to_remove.add(line_number)

                cleaned_code = "\n".join(
                line
                for index, line in enumerate(
                    cleaned_code.splitlines(),
                    start=1,
                )
                if index not in lines_to_remove
            ).strip("\n")

            except SyntaxError:
                pass

        # The target applier replaces only the target definition. Discard any
        # module-level imports returned by the model and place required imports
        # inside the function/method that will use them.
        required_imports = self._context_imports(supporting_context)
        cleaned_code = self._move_imports_into_target(
            cleaned_code,
            required_imports,
        )
        self._reject_near_miss_helper_names(
            cleaned_code,
            supporting_context,
        )

        original_lines = original_code.splitlines()

        base_indent = ""
        for line in original_lines:
            if line.strip():
                base_indent = re.match(r"[ \t]*", line).group()
                break

        if base_indent:
            cleaned_code = textwrap.indent(
                cleaned_code,
                base_indent,
                predicate=lambda line: bool(line.strip()),
            )

        return cleaned_code

    def generate(
        self,
        original_code: str,
        user_request: str,
        supporting_context: str = "",
    ) -> str:
        if not isinstance(original_code, str) or not original_code.strip():
            raise ValueError("Original code cannot be empty.")

        if not isinstance(user_request, str) or not user_request.strip():
            raise ValueError("User request cannot be empty.")

        if not isinstance(supporting_context, str):
            raise ValueError("Supporting context must be a string.")

        prompt = f"""
You are an AI software engineering assistant.

Your task is to modify exactly one existing Python target definition.

Supporting Context:
{supporting_context or "No additional context provided."}

Original Target Code:
{original_code}

User Request:
{user_request}

Strict Instructions:
- Return the complete modified target definition.
- Preserve the target's original name and definition type.
- Return exactly ONE top-level function, async function, or class definition.
- Do not create additional top-level functions or classes.
- Do not return a complete program or an entry point such as main().
- Do not modify code outside the target definition.
- Inspect the implementations of the existing helper functions in Supporting Context.
- When an existing helper directly implements behavior requested by the user, call that helper instead of reimplementing the behavior inline.
- Use the exact function name shown for that helper; do not substitute a guessed or more familiar name.
- Treat every helper name in Supporting Context as an exact Python identifier.
- Copy helper identifiers character-for-character; never correct spelling or invent abbreviations.
- If the available helper is named "devide", call "devide", not "divide".
- If the available helper is named "mult", call "mult", not "mul".
- Do not invent calls to helpers that are not present in Supporting Context.
- Use the file paths and suggested imports in Supporting Context to determine how to import helpers.
- If a selected helper is relevant to a requested operation, do not replace its call with a built-in operator or duplicate implementation.
- Do not recreate, replace, or invent helper functions that already exist in the repository.
- If imports are needed, put them INSIDE the target function.
  The tool replaces only the target definition, so top-level imports cannot be added.
- Do not invent imports or functions that are not supported by the provided context.
- Preserve existing behavior unless the request requires changing it.
- Preserve the original target's leading indentation.
- Do not include Supporting Context in the returned code.
- Do not include explanations or Markdown code fences.
- Return only the modified target definition.
- Do not add imports that are already present in the supporting context.
"""

        response = self.provider.generate(prompt)

        return self._clean_response(
            response,
            supporting_context,
            original_code,
        )
