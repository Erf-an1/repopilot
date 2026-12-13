from dataclasses import dataclass

from repopilot.code_generator import CodeGenerator
from repopilot.code_validator import (
    validate_python_code,
    validate_target_structure,
)
from repopilot.diff_generator import generate_diff


@dataclass
class CodeProposalResult:
    original_code: str
    modified_code: str
    diff: str
    target_type: str = ""
    target_name: str = ""
    file_path: str = ""


class CodeChangeProposal:
    def __init__(self, provider):
        self.code_generator = CodeGenerator(provider)

    
    def create(
        self,
        original_code: str,
        user_request: str,
        supporting_context: str = "",
    ) -> CodeProposalResult:
        if not isinstance(original_code, str) or not original_code.strip():
            raise ValueError("Original code cannot be empty.")

        if not isinstance(user_request, str) or not user_request.strip():
            raise ValueError("User request cannot be empty.")

        modified_code = self.code_generator.generate(
            original_code=original_code,
            user_request=user_request,
            supporting_context=supporting_context,
        )

        print("\n===== GENERATED CODE =====")
        print(modified_code)

        if not validate_python_code(modified_code):
            raise ValueError("AI generated invalid Python code.")

        if not validate_target_structure(original_code, modified_code):
            raise ValueError("AI generated code with invalid target structure.")

        diff = generate_diff(original_code, modified_code)

        return CodeProposalResult(
            original_code=original_code,
            modified_code=modified_code,
            diff=diff,
        )
