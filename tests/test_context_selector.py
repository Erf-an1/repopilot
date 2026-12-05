from pathlib import Path

from repopilot.context_selector import extract_code, find_function
from repopilot.context import RepositoryContext
from repopilot.context_selector import extract_code, find_function, select_function
from repopilot.context_selector import (
    extract_code,
    find_function,
    select_function,
    select_class,
    select_calling_functions,
)
from repopilot.context_selector import select_called_functions
from repopilot.context import analyze_repository

def test_extract_code_returns_function_source(tmp_path: Path):
    source = """def calculate_area(radius):
    return 3.14 * radius ** 2


def calculate_diameter(radius):
    return 2 * radius
"""
    file_path = tmp_path / "example.py"
    file_path.write_text(source, encoding="utf-8")

    result = extract_code(file_path, 1, 2)

    assert result == """def calculate_area(radius):
    return 3.14 * radius ** 2"""


def test_extract_code_returns_class_source(tmp_path: Path):
    source = """class Circle:
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return 3.14 * self.radius ** 2
"""
    file_path = tmp_path / "example.py"
    file_path.write_text(source, encoding="utf-8")

    result = extract_code(file_path, 1, 6)

    assert result == source.rstrip()


def test_extract_code_rejects_invalid_line_range(tmp_path: Path):
    file_path = tmp_path / "example.py"
    file_path.write_text("print('hello')\n", encoding="utf-8")

    try:
        extract_code(file_path, 0, 1)
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_extract_code_rejects_reversed_line_range(tmp_path: Path):
    file_path = tmp_path / "example.py"
    file_path.write_text("print('hello')\n", encoding="utf-8")

    try:
        extract_code(file_path, 2, 1)
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_find_function_returns_matching_function():
    analysis = {
        "functions": [
            {
                "name": "calculate_area",
                "line": 1,
                "end_line": 2,
            },
            {
                "name": "calculate_diameter",
                "line": 5,
                "end_line": 6,
            },
        ],
        "classes": [],
    }

    result = find_function(analysis, "calculate_area")

    assert result == {
        "name": "calculate_area",
        "line": 1,
        "end_line": 2,
    }


def test_find_function_returns_none_when_not_found():
    analysis = {
        "functions": [],
        "classes": [],
    }

    result = find_function(analysis, "calculate_area")

    assert result is None


def test_find_function_returns_matching_method():
    analysis = {
        "functions": [],
        "classes": [
            {
                "name": "Circle",
                "line": 1,
                "end_line": 6,
                "methods": [
                    {
                        "name": "__init__",
                        "line": 2,
                        "end_line": 3,
                    },
                    {
                        "name": "area",
                        "line": 5,
                        "end_line": 6,
                    },
                ],
                "classes": [],
            }
        ],
    }

    result = find_function(analysis, "area")

    assert result == {
        "name": "area",
        "line": 5,
        "end_line": 6,
    }


def test_find_function_returns_none_for_missing_method():
    analysis = {
        "functions": [],
        "classes": [
            {
                "name": "Circle",
                "methods": [],
                "classes": [],
            }
        ],
    }

    result = find_function(analysis, "area")

    assert result is None


def test_select_function_returns_matches_from_multiple_files(tmp_path: Path):
    circle_source = """def calculate_area(radius):
    return 3.14 * radius ** 2
"""

    rectangle_source = """def calculate_area(width, height):
    return width * height
"""

    circle_file = tmp_path / "circle.py"
    rectangle_file = tmp_path / "rectangle.py"

    circle_file.write_text(circle_source, encoding="utf-8")
    rectangle_file.write_text(rectangle_source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
            "rectangle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
        },
    )

    results = select_function(context, "calculate_area")

    assert len(results) == 2

    assert results[0]["file"] == "circle.py"
    assert results[0]["code"] == circle_source.rstrip()

    assert results[1]["file"] == "rectangle.py"
    assert results[1]["code"] == rectangle_source.rstrip()


def test_select_function_returns_empty_list_when_not_found(tmp_path: Path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "example.py": {
                "functions": [],
                "classes": [],
            }
        },
    )

    results = select_function(context, "calculate_area")

    assert results == []


def test_select_class_returns_matching_class(tmp_path: Path):
    source = """class Circle:
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return 3.14 * self.radius ** 2
"""
    file_path = tmp_path / "circle.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 1,
                        "end_line": 6,
                        "methods": [],
                        "classes": [],
                    }
                ],
            }
        },
    )

    results = select_class(context, "Circle")

    assert len(results) == 1
    assert results[0]["file"] == "circle.py"
    assert results[0]["code"] == source.rstrip()


def test_select_class_finds_nested_class(tmp_path: Path):
    source = """class Outer:
    class Inner:
        def hello(self):
            return "Hello"
"""
    file_path = tmp_path / "example.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "example.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Outer",
                        "line": 1,
                        "end_line": 4,
                        "methods": [],
                        "classes": [
                            {
                                "name": "Inner",
                                "line": 2,
                                "end_line": 4,
                                "methods": [],
                                "classes": [],
                            }
                        ],
                    }
                ],
            }
        },
    )

    results = select_class(context, "Inner")

    assert len(results) == 1
    assert results[0]["file"] == "example.py"
    assert results[0]["code"] == """    class Inner:
        def hello(self):
            return "Hello\""""


def test_select_class_returns_all_matching_classes(tmp_path: Path):
    circle_source = """class Shape:
    pass
"""
    rectangle_source = """class Shape:
    pass
"""

    (tmp_path / "circle.py").write_text(
        circle_source, encoding="utf-8"
    )
    (tmp_path / "rectangle.py").write_text(
        rectangle_source, encoding="utf-8"
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Shape",
                        "line": 1,
                        "end_line": 2,
                        "methods": [],
                        "classes": [],
                    }
                ],
            },
            "rectangle.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Shape",
                        "line": 1,
                        "end_line": 2,
                        "methods": [],
                        "classes": [],
                    }
                ],
            },
        },
    )

    results = select_class(context, "Shape")

    assert len(results) == 2
    assert results[0]["file"] == "circle.py"
    assert results[1]["file"] == "rectangle.py"


def test_select_class_returns_empty_list_when_not_found(tmp_path: Path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "example.py": {
                "functions": [],
                "classes": [],
            }
        },
    )

    results = select_class(context, "MissingClass")

    assert results == []

def test_select_function_returns_all_matching_methods_in_same_file(tmp_path: Path):
    source = """class First:
    def run(self):
        return "first"

class Second:
    def run(self):
        return "second"
"""
    file_path = tmp_path / "example.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "example.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "First",
                        "line": 1,
                        "end_line": 3,
                        "methods": [
                            {
                                "name": "run",
                                "line": 2,
                                "end_line": 3,
                            }
                        ],
                        "classes": [],
                    },
                    {
                        "name": "Second",
                        "line": 5,
                        "end_line": 7,
                        "methods": [
                            {
                                "name": "run",
                                "line": 6,
                                "end_line": 7,
                            }
                        ],
                        "classes": [],
                    },
                ],
            }
        },
    )

    results = select_function(context, "run")

    assert len(results) == 2
    assert results[0]["code"] == '    def run(self):\n        return "first"'
    assert results[1]["code"] == '    def run(self):\n        return "second"'


def test_select_called_functions_finds_imported_function(tmp_path):
    main_file = tmp_path / "main.py"
    helper_file = tmp_path / "helpers.py"

    main_file.write_text(
        "from helpers import validate_price as check_price\n"
        "\n"
        "def calculate_total(price):\n"
        "    check_price(price)\n",
        encoding="utf-8",
    )

    helper_file.write_text(
        "def validate_price(price):\n"
        "    if price < 0:\n"
        "        raise ValueError('Invalid price')\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "calculate_total",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["check_price"],
                    }
                ],
                "classes": [],
            },
            "helpers.py": {
                "functions": [
                    {
                        "name": "validate_price",
                        "line": 1,
                        "end_line": 3,
                        "calls": [],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["helpers.py"],
            "helpers.py": [],
        },
    )

    selected_function = {
        "file": "main.py",
        "function": context.analysis["main.py"]["functions"][0],
        "code": (
            "def calculate_total(price):\n"
            "    check_price(price)"
        ),
    }

    results = select_called_functions(context, selected_function)

    assert len(results) == 1
    assert results[0]["file"] == "helpers.py"
    assert results[0]["function"]["name"] == "validate_price"
    assert "Invalid price" in results[0]["code"]



def test_select_called_functions_finds_transitive_dependencies(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.context_selector import (
        select_function,
        select_called_functions,
    )

    main_file = tmp_path / "main.py"
    validation_file = tmp_path / "validation.py"
    normalization_file = tmp_path / "normalization.py"

    main_file.write_text(
        "from validation import validate_price\n"
        "\n"
        "def calculate_total(price):\n"
        "    validate_price(price)\n",
        encoding="utf-8",
    )

    validation_file.write_text(
        "from normalization import normalize_price\n"
        "\n"
        "def validate_price(price):\n"
        "    normalize_price(price)\n",
        encoding="utf-8",
    )

    normalization_file.write_text(
        "def normalize_price(price):\n"
        "    return round(price, 2)\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "calculate_total",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["validate_price"],
                    }
                ],
                "classes": [],
            },
            "validation.py": {
                "functions": [
                    {
                        "name": "validate_price",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["normalize_price"],
                    }
                ],
                "classes": [],
            },
            "normalization.py": {
                "functions": [
                    {
                        "name": "normalize_price",
                        "line": 1,
                        "end_line": 2,
                        "calls": [],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["validation.py"],
            "validation.py": ["normalization.py"],
            "normalization.py": [],
        },
    )

    selected = select_function(context, "calculate_total")
    assert len(selected) == 1

    dependencies = select_called_functions(context, selected[0])

    dependency_names = [
        item["function"]["name"]
        for item in dependencies
    ]

    assert "validate_price" in dependency_names
    assert "normalize_price" in dependency_names
    assert len(dependencies) == 2


def test_select_called_functions_handles_circular_dependencies(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.context_selector import (
        select_function,
        select_called_functions,
    )

    main_file = tmp_path / "main.py"
    helper_file = tmp_path / "helper.py"

    main_file.write_text(
        "from helper import helper_function\n"
        "\n"
        "def main_function():\n"
        "    helper_function()\n",
        encoding="utf-8",
    )

    helper_file.write_text(
        "from main import main_function\n"
        "\n"
        "def helper_function():\n"
        "    main_function()\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "main_function",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["helper_function"],
                    }
                ],
                "classes": [],
            },
            "helper.py": {
                "functions": [
                    {
                        "name": "helper_function",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["main_function"],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["helper.py"],
            "helper.py": ["main.py"],
        },
    )

    selected = select_function(context, "main_function")
    assert len(selected) == 1

    dependencies = select_called_functions(context, selected[0])

    assert len(dependencies) == 1
    assert dependencies[0]["function"]["name"] == "helper_function"



def test_select_called_functions_finds_module_import(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.context_selector import (
        select_function,
        select_called_functions,
    )

    main_file = tmp_path / "main.py"
    helper_file = tmp_path / "helpers.py"

    main_file.write_text(
        "import helpers as h\n"
        "\n"
        "def calculate_total(price):\n"
        "    h.validate_price(price)\n",
        encoding="utf-8",
    )

    helper_file.write_text(
        "def validate_price(price):\n"
        "    if price < 0:\n"
        "        raise ValueError('Invalid price')\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "calculate_total",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["validate_price"],
                        "qualified_calls": ["h.validate_price"],
                    }
                ],
                "classes": [],
            },
            "helpers.py": {
                "functions": [
                    {
                        "name": "validate_price",
                        "line": 1,
                        "end_line": 3,
                        "calls": [],
                        "qualified_calls": [],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["helpers.py"],
            "helpers.py": [],
        },
    )

    selected = select_function(context, "calculate_total")
    assert len(selected) == 1

    dependencies = select_called_functions(context, selected[0])

    assert len(dependencies) == 1
    assert dependencies[0]["function"]["name"] == "validate_price"
    assert dependencies[0]["file"] == "helpers.py"


def test_select_called_functions_finds_multiple_dependencies_in_same_file(
    tmp_path,
):
    from repopilot.context import analyze_repository

    project = tmp_path / "project"
    project.mkdir()

    source_file = project / "main.py"
    source_file.write_text(
        "def calculate_total(price):\n"
        "    validated = validate_price(price)\n"
        "    return add_tax(validated)\n"
        "\n"
        "def validate_price(price):\n"
        "    return max(price, 0)\n"
        "\n"
        "def add_tax(price):\n"
        "    return price * 1.1\n",
        encoding="utf-8",
    )

    context = analyze_repository(project)
    selected = select_function(context, "calculate_total")

    assert len(selected) == 1

    results = select_called_functions(context, selected[0])
    names = {item["function"]["name"] for item in results}

    assert names == {"validate_price", "add_tax"}



def test_select_called_functions_prefers_imported_function_over_local_name(
    tmp_path,
):
    from repopilot.context import analyze_repository
    from repopilot.context_selector import (
        select_called_functions,
        select_function,
    )

    project = tmp_path / "project"
    project.mkdir()

    (project / "main.py").write_text(
        """
from payments import validate

def validate(value):
    return value

def process_payment(value):
    return validate(value)
""",
        encoding="utf-8",
    )

    (project / "payments.py").write_text(
        """
def validate(value):
    return max(value, 0)
""",
        encoding="utf-8",
    )

    context = analyze_repository(project)
    selected = select_function(context, "process_payment")

    assert len(selected) == 1

    results = select_called_functions(context, selected[0])

    assert len(results) == 1
    assert results[0]["file"].endswith("payments.py")
    assert results[0]["function"]["name"] == "validate"



def test_select_called_functions_finds_class_method_dependencies(
    tmp_path,
):
    from repopilot.context import analyze_repository
    from repopilot.context_selector import (
        select_called_functions,
        select_function,
    )

    project = tmp_path / "project"
    project.mkdir()

    (project / "payment.py").write_text(
        """
class Payment:
    def validate(self, amount):
        return amount > 0

    def process(self, amount):
        if self.validate(amount):
            return self.save(amount)

    def save(self, amount):
        return amount
""",
        encoding="utf-8",
    )

    context = analyze_repository(project)

    selected = select_function(context, "process")

    assert len(selected) == 1
    assert selected[0]["function"]["name"] == "process"

    results = select_called_functions(context, selected[0])

    names = {
        item["function"]["name"]
        for item in results
    }

    assert names == {"validate", "save"}



def test_select_called_functions_finds_inherited_method(tmp_path):
    from repopilot.context import analyze_repository
    from repopilot.context_selector import (
        select_called_functions,
        select_function,
    )

    project = tmp_path / "project"
    project.mkdir()

    (project / "payment.py").write_text(
        """
class BasePayment:
    def validate(self, amount):
        return amount > 0


class Payment(BasePayment):
    def process(self, amount):
        if self.validate(amount):
            return amount
        return 0
""",
        encoding="utf-8",
    )

    context = analyze_repository(project)
    selected = select_function(context, "process")

    assert len(selected) == 1

    results = select_called_functions(context, selected[0])

    assert len(results) == 1
    assert results[0]["function"]["name"] == "validate"
    assert results[0]["file"] == "payment.py"
    assert "class BasePayment" in results[0]["code"] or (
        "def validate" in results[0]["code"]
    )


def test_select_called_functions_finds_inherited_method_from_another_file(tmp_path):
    from repopilot.context import analyze_repository
    from repopilot.context_selector import (
        select_called_functions,
        select_function,
    )

    project = tmp_path / "project"
    project.mkdir()

    (project / "base.py").write_text(
        """
class BasePayment:
    def validate(self, amount):
        return amount > 0
""",
        encoding="utf-8",
    )

    (project / "payment.py").write_text(
        """
from base import BasePayment

class Payment(BasePayment):
    def process(self, amount):
        if self.validate(amount):
            return amount
        return 0
""",
        encoding="utf-8",
    )

    context = analyze_repository(project)

    selected = select_function(context, "process")

    assert len(selected) == 1

    results = select_called_functions(context, selected[0])

    assert len(results) == 1
    assert results[0]["function"]["name"] == "validate"
    assert results[0]["file"] == "base.py"
    assert "def validate" in results[0]["code"]


def test_select_called_functions_finds_multiple_inherited_methods(tmp_path):
    from repopilot.context import analyze_repository
    from repopilot.context_selector import (
        select_called_functions,
        select_function,
    )

    project = tmp_path / "project"
    project.mkdir()

    (project / "payment.py").write_text(
        """
class Validator:
    def validate(self, amount):
        return amount > 0


class Logger:
    def log(self, message):
        return message


class Payment(Validator, Logger):
    def process(self, amount):
        if self.validate(amount):
            self.log("Payment accepted")
            return amount
        return 0
""",
        encoding="utf-8",
    )

    context = analyze_repository(project)

    selected = select_function(context, "process")

    assert len(selected) == 1

    results = select_called_functions(context, selected[0])

    names = {item["function"]["name"] for item in results}

    assert names == {"validate", "log"}



def test_select_calling_functions_finds_class_method(tmp_path: Path):
    source = """def calculate_area(radius):
    return radius ** 2


class Circle:
    def area(self):
        return calculate_area(5)
"""
    file_path = tmp_path / "example.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "example.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                        "calls": [],
                    }
                ],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 5,
                        "end_line": 7,
                        "methods": [
                            {
                                "name": "area",
                                "line": 6,
                                "end_line": 7,
                                "calls": ["calculate_area"],
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    selected_function = {
        "file": "example.py",
        "function": context.analysis["example.py"]["functions"][0],
        "code": "def calculate_area(radius):\n    return radius ** 2",
    }

    results = select_calling_functions(context, selected_function)

    assert len(results) == 1
    assert results[0]["file"] == "example.py"
    assert results[0]["function"]["name"] == "area"
    assert results[0]["class"]["name"] == "Circle"



def test_select_calling_functions_finds_imported_function(tmp_path: Path):
    geometry = tmp_path / "geometry.py"
    geometry.write_text(
        "def calculate_area(radius):\n"
        "    return radius ** 2\n",
        encoding="utf-8",
    )

    main = tmp_path / "main.py"
    main.write_text(
        "from geometry import calculate_area\n\n"
        "def show_area():\n"
        "    return calculate_area(5)\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)
    selected = select_function(context, "calculate_area")[0]

    results = select_calling_functions(context, selected)

    assert len(results) == 1
    assert results[0]["file"] == "main.py"
    assert results[0]["function"]["name"] == "show_area"


def test_select_calling_functions_finds_import_alias(tmp_path: Path):
    geometry = tmp_path / "geometry.py"
    geometry.write_text(
        "def calculate_area(radius):\n"
        "    return radius ** 2\n",
        encoding="utf-8",
    )

    main = tmp_path / "main.py"
    main.write_text(
        "from geometry import calculate_area as area\n\n"
        "def show_area():\n"
        "    return area(5)\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)
    selected = select_function(context, "calculate_area")[0]

    results = select_calling_functions(context, selected)

    assert len(results) == 1
    assert results[0]["file"] == "main.py"
    assert results[0]["function"]["name"] == "show_area"


def test_select_calling_functions_ignores_unrelated_same_name(tmp_path: Path):
    first = tmp_path / "first.py"
    first.write_text(
        "def calculate_area(radius):\n"
        "    return radius ** 2\n",
        encoding="utf-8",
    )

    second = tmp_path / "second.py"
    second.write_text(
        "def calculate_area(radius):\n"
        "    return radius * 3\n\n"
        "def show_area():\n"
        "    return calculate_area(5)\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)
    selected = next(
        item
        for item in select_function(context, "calculate_area")
        if item["file"] == "first.py"
    )

    results = select_calling_functions(context, selected)

    assert results == []
