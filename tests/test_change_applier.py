import pytest

from repopilot.change_applier import ChangeApplier


def test_applier_modifies_only_target_function(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "import math\n\n"
        "def calculate_area(radius):\n"
        "    return radius ** 2\n\n"
        "def calculate_diameter(radius):\n"
        "    return radius * 2\n"
    )

    modified_target = (
        "def calculate_area(radius):\n"
        "    if radius < 0:\n"
        "        raise ValueError('Invalid radius')\n"
        "    return radius ** 2\n"
    )

    expected = (
        "import math\n\n"
        "def calculate_area(radius):\n"
        "    if radius < 0:\n"
        "        raise ValueError('Invalid radius')\n"
        "    return radius ** 2\n\n"
        "def calculate_diameter(radius):\n"
        "    return radius * 2\n"
    )

    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    result = applier.apply(
        "sample.py",
        original,
        modified_target,
        start_line=3,
        end_line=4,
    )

    assert result == source.resolve()
    assert source.read_text(encoding="utf-8") == expected


def test_applier_preserves_class_method_structure(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "class Calculator:\n"
        "    def calculate(self, value):\n"
        "        return value\n"
    )

    modified_target = (
        "    def calculate(self, value):\n"
        "        if value < 0:\n"
        "            raise ValueError('Invalid value')\n"
        "        return value\n"
    )

    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    applier.apply(
        "sample.py",
        original,
        modified_target,
        start_line=2,
        end_line=3,
    )

    assert "class Calculator:" in source.read_text(encoding="utf-8")
    assert "    def calculate(self, value):" in source.read_text(
        encoding="utf-8"
    )


def test_applier_rejects_modified_file(tmp_path):
    source = tmp_path / "sample.py"
    source.write_text("def calculate():\n    return 1\n", encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(RuntimeError, match="changed"):
        applier.apply(
            "sample.py",
            "def calculate():\n    return 2\n",
            "def calculate():\n    return 3\n",
            start_line=1,
            end_line=2,
        )


def test_applier_rejects_path_outside_repository(tmp_path):
    repository = tmp_path / "repo"
    repository.mkdir()

    outside = tmp_path / "outside.py"
    outside.write_text("x = 1\n", encoding="utf-8")

    applier = ChangeApplier(repository)

    with pytest.raises(ValueError, match="outside"):
        applier.apply(
            outside,
            "x = 1\n",
            "x = 2\n",
            start_line=1,
            end_line=1,
        )


def test_applier_rejects_invalid_python(tmp_path):
    source = tmp_path / "sample.py"
    original = "def calculate():\n    return 1\n"
    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="invalid Python"):
        applier.apply(
            "sample.py",
            original,
            "def calculate(:\n",
            start_line=1,
            end_line=2,
        )

    assert source.read_text(encoding="utf-8") == original


def test_applier_rejects_renamed_target(tmp_path):
    source = tmp_path / "sample.py"
    original = "def calculate():\n    return 1\n"
    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="target structure"):
        applier.apply(
            "sample.py",
            original,
            "def compute():\n    return 2\n",
            start_line=1,
            end_line=2,
        )


def test_applier_rejects_changed_parent_class(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "class Calculator:\n"
        "    def calculate(self):\n"
        "        return 1\n\n"
        "    def reset(self):\n"
        "        return None\n"
    )

    modified_target = (
        "    class Other:\n"
        "        def calculate(self):\n"
        "            return 2\n"
    )

    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="invalid target structure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=2,
            end_line=3,
        )