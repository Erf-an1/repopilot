import difflib


def generate_diff(original_code: str, modified_code: str) -> str:
    if not isinstance(original_code, str):
        raise ValueError("Original code must be a string.")

    if not isinstance(modified_code, str):
        raise ValueError("Modified code must be a string.")

    original_lines = original_code.splitlines()
    modified_lines = modified_code.splitlines()

    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile="original",
        tofile="proposed",
        lineterm="",
    )

    return "\n".join(diff)