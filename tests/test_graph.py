
from repopilot.graph import build_dependency_graph


def test_build_dependency_graph(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "helpers.py").write_text(
        "def validate(value):\n"
        "    return value > 0\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import add\n"
        "import helpers\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result == {
        "calculator.py": [],
        "helpers.py": [],
        "main.py": [
            "calculator.py",
            "helpers.py",
        ],
    }



def test_graph_removes_duplicate_dependencies(tmp_path):
    (tmp_path / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from helpers import clean\n"
        "from helpers import clean as clean_text\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result["main.py"] == ["helpers.py"]


def test_graph_keeps_independent_files(tmp_path):
    (tmp_path / "main.py").write_text(
        "print('hello')\n",
        encoding="utf-8",
    )

    (tmp_path / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result == {
        "helpers.py": [],
        "main.py": [],
    }


def test_graph_builds_multiple_dependencies(tmp_path):
    (tmp_path / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from helpers import clean\n"
        "from calculator import add\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result["main.py"] == [
        "calculator.py",
        "helpers.py",
    ]


def test_find_circular_dependencies():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "main.py": ["calculator.py"],
        "calculator.py": ["helpers.py"],
        "helpers.py": ["main.py"],
    }

    result = find_circular_dependencies(graph)

    assert result == [
        [
            "calculator.py",
            "helpers.py",
            "main.py",
            "calculator.py",
        ]
    ]



def test_find_multiple_circular_dependencies():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "a.py": ["b.py"],
        "b.py": ["a.py"],
        "c.py": ["d.py"],
        "d.py": ["c.py"],
    }

    result = find_circular_dependencies(graph)

    assert len(result) == 2

    cycles = {
        frozenset(cycle[:-1])
        for cycle in result
    }

    assert cycles == {
        frozenset({"a.py", "b.py"}),
        frozenset({"c.py", "d.py"}),
    }



def test_find_circular_dependencies_returns_empty_for_acyclic_graph():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "main.py": ["calculator.py", "helpers.py"],
        "calculator.py": ["helpers.py"],
        "helpers.py": [],
    }

    result = find_circular_dependencies(graph)

    assert result == []



def test_find_cycle_with_independent_nodes():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "main.py": ["helpers.py"],
        "helpers.py": ["main.py"],
        "calculator.py": [],
        "utils.py": [],
    }

    result = find_circular_dependencies(graph)

    assert len(result) == 1
    assert set(result[0][:-1]) == {"main.py", "helpers.py"}
    assert result[0][0] == result[0][-1]



def test_find_self_dependency_cycle():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "main.py": ["main.py"],
        "helpers.py": [],
    }

    result = find_circular_dependencies(graph)

    assert result == [["main.py", "main.py"]]



def test_graph_resolves_relative_imports(tmp_path):
    from repopilot.graph import build_dependency_graph

    package = tmp_path / "pkg"
    package.mkdir()

    (package / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (package / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (package / "main.py").write_text(
        "from .helpers import clean\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result["pkg/main.py"] == ["pkg/helpers.py"]
    assert result["pkg/helpers.py"] == []
    assert result["pkg/__init__.py"] == []



def test_graph_resolves_dependencies_between_packages(tmp_path):
    from repopilot.graph import build_dependency_graph

    package_a = tmp_path / "package_a"
    package_b = tmp_path / "package_b"

    package_a.mkdir()
    package_b.mkdir()

    (package_a / "__init__.py").write_text("", encoding="utf-8")
    (package_b / "__init__.py").write_text("", encoding="utf-8")

    (package_b / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (package_a / "main.py").write_text(
        "from package_b.helpers import clean\n",
        encoding="utf-8",
    )

    result = build_dependency_graph(tmp_path)

    assert result["package_a/main.py"] == [
        "package_b/helpers.py"
    ]
    assert result["package_b/helpers.py"] == []



def test_find_overlapping_circular_dependencies():
    from repopilot.graph import find_circular_dependencies

    graph = {
        "a.py": ["b.py"],
        "b.py": ["c.py", "d.py"],
        "c.py": ["a.py"],
        "d.py": ["b.py"],
    }

    result = find_circular_dependencies(graph)

    cycles = {
        frozenset(cycle[:-1])
        for cycle in result
    }

    assert cycles == {
        frozenset({"a.py", "b.py", "c.py"}),
        frozenset({"b.py", "d.py"}),
    }
