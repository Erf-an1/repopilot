
import ast
import re
import textwrap

class CodeGenerator:
    def __init__(self, provider):
        self.provider = provider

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
