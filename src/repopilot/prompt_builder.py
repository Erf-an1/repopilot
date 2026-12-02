def build_prompt(
    user_request: str,
    selected_context: str,
) -> str:
    prompt = f"""You are an AI software engineering assistant.

Your task is to help the user with their software project.

Repository Context:
{selected_context}

User Request:
{user_request}

Instructions:
- Use the provided repository context.
- Do not assume information that is not present in the context.
- If the context is insufficient, clearly state what additional information is needed.
- Provide a clear and accurate response.
"""

    return prompt