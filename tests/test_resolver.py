
from repopilot.resolver import resolve_project_imports


def test_resolver_finds_imported_function(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import add as sum_numbers\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result == [
        {
            "source_file": "main.py",
            "module": "calculator",
            "imported_name": "add",
            "alias": "sum_numbers",
            "target_file": "calculator.py",
            "status": "resolved",
        }
    ]


def test_resolver_detects_missing_module(tmp_path):
    (tmp_path / "main.py").write_text(
        "from calculator import add\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result[0]["status"] == "module_not_found"
    assert result[0]["target_file"] is None


def test_resolver_detects_missing_symbol(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def subtract(a, b):\n"
        "    return a - b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import add\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result[0]["status"] == "symbol_not_found"
    assert result[0]["target_file"] == "calculator.py"



def test_resolver_finds_multiple_imported_symbols(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n\n"
        "def subtract(a, b):\n"
        "    return a - b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import add, subtract\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert [item["status"] for item in result] == [
        "resolved",
        "resolved",
    ]


def test_resolver_finds_imported_class(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "class Calculator:\n"
        "    pass\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import Calculator\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result[0]["status"] == "resolved"


def test_resolver_finds_module_import(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "import calculator as calc\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result == [
        {
            "source_file": "main.py",
            "module": "calculator",
            "imported_name": "calculator",
            "alias": "calc",
            "target_file": "calculator.py",
            "status": "resolved",
        }
    ]



def test_resolver_detects_standard_library_import(tmp_path):
    (tmp_path / "main.py").write_text(
        "import os\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result[0]["module"] == "os"
    assert result[0]["status"] == "external"


def test_resolver_detects_external_from_import(tmp_path):
    (tmp_path / "main.py").write_text(
        "from pathlib import Path\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert result[0]["module"] == "pathlib"
    assert result[0]["imported_name"] == "Path"
    assert result[0]["status"] == "external"



def test_resolver_finds_relative_import(tmp_path):
    package = tmp_path / "calculator"
    package.mkdir()

    (package / "__init__.py").write_text("", encoding="utf-8")

    (package / "helpers.py").write_text(
        "def validate(value):\n"
        "    return value > 0\n",
        encoding="utf-8",
    )

    (package / "operations.py").write_text(
        "from .helpers import validate\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    matching = [
        item for item in result
        if item["source_file"] == "calculator/operations.py"
    ]

    assert matching[0]["module"] == "calculator.helpers"
    assert matching[0]["imported_name"] == "validate"
    assert matching[0]["target_file"] == "calculator/helpers.py"
    assert matching[0]["status"] == "resolved"


def test_resolver_finds_relative_module_import(tmp_path):
    package = tmp_path / "calculator"
    package.mkdir()

    (package / "__init__.py").write_text("", encoding="utf-8")

    (package / "helpers.py").write_text(
        "def validate(value):\n"
        "    return value > 0\n",
        encoding="utf-8",
    )

    (package / "operations.py").write_text(
        "from . import helpers\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    matching = [
        item for item in result
        if item["source_file"] == "calculator/operations.py"
    ]

    assert matching[0]["module"] == "calculator.helpers"
    assert matching[0]["imported_name"] == "helpers"
    assert matching[0]["target_file"] == "calculator/helpers.py"
    assert matching[0]["status"] == "resolved"



def test_resolver_finds_parent_relative_import(tmp_path):
    utils = tmp_path / "utils"
    calculator = tmp_path / "calculator"
    operations = calculator / "operations"

    utils.mkdir()
    operations.mkdir(parents=True)

    (utils / "__init__.py").write_text("", encoding="utf-8")
    (utils / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (calculator / "__init__.py").write_text("", encoding="utf-8")
    (operations / "__init__.py").write_text("", encoding="utf-8")

    (operations / "calculate.py").write_text(
        "from ...utils.helpers import clean\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    matching = [
        item for item in result
        if item["source_file"] == "calculator/operations/calculate.py"
    ]

    assert matching[0]["module"] == "utils.helpers"
    assert matching[0]["imported_name"] == "clean"
    assert matching[0]["target_file"] == "utils/helpers.py"
    assert matching[0]["status"] == "resolved"


def test_resolver_detects_invalid_relative_import(tmp_path):
    package = tmp_path / "calculator"
    package.mkdir()

    (package / "__init__.py").write_text("", encoding="utf-8")

    (package / "operations.py").write_text(
        "from ....utils import clean\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    assert len(result) == 1
    assert result[0]["status"] == "module_not_found"
    assert result[0]["target_file"] is None



def test_resolver_finds_imported_submodule(tmp_path):
    package = tmp_path / "calculator"
    package.mkdir()

    (package / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (package / "helpers.py").write_text(
        "def validate(value):\n"
        "    return value > 0\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from calculator import helpers\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(tmp_path)

    matching = [
        item for item in result
        if item["source_file"] == "main.py"
    ]

    assert matching[0]["module"] == "calculator.helpers"
    assert matching[0]["imported_name"] == "helpers"
    assert matching[0]["target_file"] == "calculator/helpers.py"
    assert matching[0]["status"] == "resolved"



def test_resolver_records_import_location_and_scope(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "def calculate():\n"
        "    from calculator import add\n"
        "    return add(2, 3)\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(
        tmp_path,
        include_location=True,
    )

    matching = [
        item for item in result
        if item["source_file"] == "main.py"
    ]

    assert len(matching) == 1
    assert matching[0]["line"] == 2
    assert matching[0]["scope"] == "function: calculate"



def test_resolver_records_nested_class_and_method_scope(tmp_path):
    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "class Calculator:\n"
        "    def calculate(self):\n"
        "        from calculator import add\n"
        "        return add(2, 3)\n",
        encoding="utf-8",
    )

    result = resolve_project_imports(
        tmp_path,
        include_location=True,
    )

    matching = [
        item for item in result
        if item["source_file"] == "main.py"
    ]

    assert len(matching) == 1
    assert matching[0]["line"] == 3
    assert matching[0]["scope"] == (
        "class: Calculator > function: calculate"
    )

