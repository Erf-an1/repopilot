from repopilot.code_generator import CodeGenerator
from repopilot.providers.mock import MockProvider


def test_code_generator_creates_proposal():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    proposal = generator.generate(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert proposal is not None
    assert isinstance(proposal, str)


def test_code_generator_rejects_empty_code():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    try:
        generator.generate(
            original_code="",
            user_request="Add type hints",
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_code_generator_rejects_empty_request():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    try:
        generator.generate(
            original_code="def add(a, b):\n    return a + b",
            user_request="",
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_code_generator_includes_supporting_context():
    class RecordingProvider:
        def __init__(self):
            self.prompt = None

        def generate(self, prompt):
            self.prompt = prompt
            return "def calculate_area(radius):\n    return radius"

    provider = RecordingProvider()
    generator = CodeGenerator(provider)

    generator.generate(
        original_code="def calculate_area(radius):\n    return radius",
        user_request="Add validation",
        supporting_context="import math",
    )

    assert "import math" in provider.prompt
    assert "Do not add imports that are already present" in provider.prompt


def test_code_generator_requires_relevant_existing_helpers_to_be_reused():
    class RecordingProvider:
        def __init__(self):
            self.prompt = None

        def generate(self, prompt):
            self.prompt = prompt
            return "def greet(name):\n    return name"

    provider = RecordingProvider()
    generator = CodeGenerator(provider)

    generator.generate(
        original_code="def greet(name):\n    print('Hello')",
        user_request="Use the existing subtraction helper",
        supporting_context=(
            "Existing function: sub\n"
            "File: subtract/sub.py\n"
            "Suggested import: from subtract.sub import sub\n"
            "Code:\n"
            "def sub(a, b):\n    return a - b"
        ),
    )

    assert "call that helper instead of reimplementing" in provider.prompt
    assert "Use the exact function name shown" in provider.prompt
    assert "do not replace its call with a built-in operator" in provider.prompt


def test_code_generator_removes_duplicate_imports():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "import math\n\n"
                "def calculate_area(radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Invalid radius')\n"
                "    return math.pi * radius ** 2"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code=(
            "def calculate_area(radius):\n"
            "    return math.pi * radius ** 2"
        ),
        user_request="Add validation",
        supporting_context="import math",
    )

    assert result.startswith("def calculate_area")
    assert "import math" not in result
    assert "ValueError" in result


def test_code_generator_preserves_method_indentation():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "def calculate_area(self, radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Invalid radius')\n"
                "    return radius * radius"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code=(
            "    def calculate_area(self, radius):\n"
            "        return radius * radius"
        ),
        user_request="Add negative radius validation",
    )

    assert result.startswith("    def calculate_area")
    assert "        if radius < 0:" in result
    assert "            raise ValueError" in result


def test_code_generator_rejects_non_string_supporting_context():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    try:
        generator.generate(
            original_code="def add(a, b):\n    return a + b",
            user_request="Add type hints",
            supporting_context=123,
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_code_generator_rejects_empty_ai_response():
    class EmptyProvider:
        def generate(self, prompt):
            return "   \n\n"

    generator = CodeGenerator(EmptyProvider())

    result = generator.generate(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert result == ""


def test_code_generator_keeps_imports_not_in_supporting_context():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "import os\n"
                "import math\n\n"
                "def calculate(radius):\n"
                "    return math.pi * radius"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code="def calculate(radius):\n    return radius",
        user_request="Use math and os",
        supporting_context="import math",
    )

    assert "import os" in result
    assert "import math" not in result
    assert "def calculate" in result


def test_code_generator_removes_markdown_code_fences():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "```python\n"
                "def calculate(radius):\n"
                "    return radius * radius\n"
                "```"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code="def calculate(radius):\n    return radius",
        user_request="Square the radius",
    )

    assert result.startswith("def calculate")
    assert "```" not in result
    assert "return radius * radius" in result


def test_code_generator_handles_explanation_before_code_fence():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "Here is the modified code:\n"
                "```python\n"
                "def calculate(radius):\n"
                "    return radius * radius\n"
                "```"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code="def calculate(radius):\n    return radius",
        user_request="Square the radius",
    )

    assert result.startswith("def calculate")
    assert "Here is the modified code" not in result
    assert "```" not in result


def test_code_generator_handles_multiple_code_fences():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "```python\n"
                "def calculate(radius):\n"
                "    return radius\n"
                "```\n"
                "Some explanation.\n"
                "```python\n"
                "def helper():\n"
                "    return 1\n"
                "```"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code="def calculate(radius):\n    return radius",
        user_request="Add a helper",
    )

    assert "def calculate" in result
    assert "def helper" in result
    assert "```" not in result


def test_code_generator_ignores_non_python_code_fences():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "```text\n"
                "Here is an explanation.\n"
                "```\n"
                "```python\n"
                "def calculate(radius):\n"
                "    return radius * radius\n"
                "```"
            )

    generator = CodeGenerator(FakeProvider())

    result = generator.generate(
        original_code="def calculate(radius):\n    return radius",
        user_request="Square the radius",
    )

    assert result.startswith("def calculate")
    assert "Here is an explanation" not in result
    assert "return radius * radius" in result



def test_code_generator_places_suggested_imports_inside_target_function():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "from helpers import calculate\n"
                "def greet(name):\n"
                "    return calculate(name)"
            )

    context = (
        "Existing function: calculate\n"
        "File: helpers.py\n"
        "Suggested import: from helpers import calculate\n"
        "Code:\n"
        "def calculate(value):\n"
        "    return value"
    )
    result = CodeGenerator(FakeProvider()).generate(
        original_code="def greet(name):\n    return name",
        user_request="Use calculate",
        supporting_context=context,
    )

    assert result.startswith("def greet")
    assert "    from helpers import calculate" in result
    assert not result.startswith("from helpers")


def test_code_generator_rejects_near_miss_helper_identifier():
    class FakeProvider:
        def generate(self, prompt):
            return (
                "def greet(name):\n"
                "    return divide(8, 2)"
            )

    context = (
        "Existing function: devide\n"
        "Suggested import: from arithmetic import devide\n"
    )

    try:
        CodeGenerator(FakeProvider()).generate(
            original_code="def greet(name):\n    return name",
            user_request="Use the existing division helper",
            supporting_context=context,
        )
    except ValueError as error:
        assert "devide" in str(error)
    else:
        assert False, "Expected near-miss helper identifier to be rejected"
