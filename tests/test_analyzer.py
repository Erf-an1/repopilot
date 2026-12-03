
from repopilot.analyzer import analyze_python_file


def test_analyzer_finds_functions(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "def hello(name):\n    pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["functions"] == [
        {
            "name": "hello",
            "line": 1,
            "end_line": 2,
            "parameters": ["name"],
            "calls": [],
            "functions": [],
            "classes": [],
        }
    ]


def test_analyzer_finds_classes_and_methods(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "class Calculator:\n"
        "    def add(self, a, b):\n"
        "        pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["classes"] == [
        {
            "name": "Calculator",
            "line": 1,
            "end_line": 3,
            "methods": [
                {
                    "name": "add",
                    "line": 2,
                    "end_line": 3,
                    "parameters": ["self", "a", "b"],
                    "calls": [],
                    "functions": [],
                    "classes": [],
                }
            ],
            "classes": [],
        }
    ]


def test_analyzer_separates_functions_and_methods(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "def standalone(x):\n"
        "    pass\n\n"
        "class Example:\n"
        "    def method(self, y):\n"
        "        pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["functions"] == [
        {
            "name": "standalone",
            "line": 1,
            "end_line": 2,
            "parameters": ["x"],
            "calls": [],
            "functions": [],
            "classes": [],
        }
    ]

    assert result["classes"][0]["methods"] == [
        {
            "name": "method",
            "line": 5,
            "end_line": 6,
            "parameters": ["self", "y"],
            "calls": [],
            "functions": [],
            "classes": [],
        }
    ]


def test_analyzer_finds_nested_functions(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def outer():\n"
        "    def middle():\n"
        "        def inner():\n"
        "            pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["functions"][0]["functions"][0]["functions"][0] == {
        "name": "inner",
        "line": 3,
        "end_line": 4,
        "parameters": [],
        "calls": [],
        "functions": [],
        "classes": [],
    }


def test_analyzer_finds_nested_classes(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def outer():\n"
        "    class Inner:\n"
        "        def method(self):\n"
        "            pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["functions"][0]["classes"][0] == {
        "name": "Inner",
        "line": 2,
        "end_line": 4,
        "methods": [
            {
                "name": "method",
                "line": 3,
                "end_line": 4,
                "parameters": ["self"],
                "calls": [],
                "functions": [],
                "classes": [],
            }
        ],
        "classes": [],
    }


def test_analyzer_finds_nested_classes_inside_classes(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "class Outer:\n"
        "    class Inner:\n"
        "        def method(self):\n"
        "            pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["classes"][0]["classes"][0] == {
        "name": "Inner",
        "line": 2,
        "end_line": 4,
        "methods": [
            {
                "name": "method",
                "line": 3,
                "end_line": 4,
                "parameters": ["self"],
                "calls": [],
                "functions": [],
                "classes": [],
            }
        ],
        "classes": [],
    }


def test_analyzer_finds_nested_function_inside_method(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "class Calculator:\n"
        "    def calculate(self, x):\n"
        "        def double():\n"
        "            return x * 2\n"
        "        return double()\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["classes"][0]["methods"][0]["functions"] == [
        {
            "name": "double",
            "line": 3,
            "end_line": 4,
            "parameters": [],
            "calls": [],
            "functions": [],
            "classes": [],
        }
    ]


def test_analyzer_finds_async_functions(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "async def fetch_data(url):\n"
        "    pass\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["functions"][0] == {
        "name": "fetch_data",
        "line": 1,
        "end_line": 2,
        "parameters": ["url"],
        "calls": [],
        "functions": [],
        "classes": [],
    }


def test_analyzer_finds_function_calls(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def calculate(x):\n"
        "    return x * 2\n"
        "\n"
        "def main():\n"
        "    result = calculate(5)\n"
        "    print(result)\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    main_function = result["functions"][1]

    assert main_function["calls"] == [
        "calculate",
        "print",
    ]


def test_analyzer_separates_nested_function_calls(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def outer():\n"
        "    def inner():\n"
        "        print('Hello')\n"
        "\n"
        "    inner()\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    outer = result["functions"][0]
    inner = outer["functions"][0]

    assert outer["calls"] == ["inner"]
    assert inner["calls"] == ["print"]


def test_analyzer_separates_nested_function_calls_inside_method(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "class Calculator:\n"
        "    def calculate(self):\n"
        "        def double(x):\n"
        "            return x * 2\n"
        "\n"
        "        result = double(5)\n"
        "        print(result)\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    method = result["classes"][0]["methods"][0]
    nested_function = method["functions"][0]

    assert method["calls"] == ["double", "print"]
    assert nested_function["calls"] == []


def test_analyzer_finds_regular_imports(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "import os\n"
        "import numpy as np\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["imports"] == [
        {
            "module": "os",
            "names": ["os"],
            "line": 1,
        },
        {
            "module": "numpy",
            "names": ["np"],
            "line": 2,
        },
    ]


def test_analyzer_finds_from_imports(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "from pathlib import Path\n"
        "from repopilot.analyzer import analyze_python_file as analyze\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    assert result["imports"] == [
        {
            "module": "pathlib",
            "names": ["Path"],
            "line": 1,
        },
        {
            "module": "repopilot.analyzer",
            "names": ["analyze"],
            "line": 2,
        },
    ]


def test_function_analysis_includes_end_line(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "def calculate_area(radius):\n"
        "    result = 3.14 * radius ** 2\n"
        "    return result\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    function = result["functions"][0]

    assert function["line"] == 1
    assert function["end_line"] == 3


def test_class_analysis_includes_end_line(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text(
        "class Circle:\n"
        "    def area(self):\n"
        "        return 3.14\n"
        "\n"
        "    def diameter(self):\n"
        "        return 2\n",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    class_info = result["classes"][0]

    assert class_info["line"] == 1
    assert class_info["end_line"] == 6


def test_analyze_class_extracts_base_classes(tmp_path):
    from repopilot.analyzer import analyze_python_file

    file_path = tmp_path / "payment.py"

    file_path.write_text(
        """
class BasePayment:
    pass

class Payment(BasePayment):
    pass

class OnlinePayment(Payment):
    pass
""",
        encoding="utf-8",
    )

    result = analyze_python_file(file_path)

    classes = {
        item["name"]: item
        for item in result["classes"]
    }

    assert "bases" not in classes["BasePayment"]
    assert classes["Payment"]["bases"] == ["BasePayment"]
    assert classes["OnlinePayment"]["bases"] == ["Payment"]
