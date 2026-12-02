class CodeGenerator:
    def __init__(self, provider):
        self.provider = provider

    def generate(self, original_code: str, user_request: str) -> str:
        if not isinstance(original_code, str) or not original_code.strip():
            raise ValueError("Original code cannot be empty.")

        if not isinstance(user_request, str) or not user_request.strip():
            raise ValueError("User request cannot be empty.")

        prompt = f"""
You are an AI software engineering assistant.

Your task is to modify the provided code according to the user's request.

Original Code:
{original_code}

User Request:
{user_request}

Instructions:
- Return the complete modified code.
- Preserve existing behavior unless the request requires changing it.
- Do not include explanations or Markdown code fences.
- Return only the modified source code.
"""

        return self.provider.generate(prompt)