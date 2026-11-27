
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
            "parameters": ["name"],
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
            "methods": [
                {
                    "name": "add",
                    "line": 2,
                    "parameters": ["self", "a", "b"],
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
            "parameters": ["x"],
            "functions": [],
            "classes": [],
        }
    ]

    assert result["classes"][0]["methods"] == [
        {
            "name": "method",
            "line": 5,
            "parameters": ["self", "y"],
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
        "parameters": [],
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
        "methods": [
            {
                "name": "method",
                "line": 3,
                "parameters": ["self"],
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
        "methods": [
            {
                "name": "method",
                "line": 3,
                "parameters": ["self"],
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
            "parameters": [],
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
        "parameters": ["url"],
        "functions": [],
        "classes": [],
    }
