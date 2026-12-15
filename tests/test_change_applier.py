import os
import stat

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



def test_applier_rejects_nonexistent_file(tmp_path):
    applier = ChangeApplier(tmp_path)

    with pytest.raises(FileNotFoundError):
        applier.apply(
            "missing.py",
            "def calculate():\n    return 1\n",
            "def calculate():\n    return 2\n",
            start_line=1,
            end_line=2,
        )


def test_applier_rejects_non_utf8_file(tmp_path):
    source = tmp_path / "sample.py"
    source.write_bytes(b"\xff\xfe\x00\x01")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="UTF-8"):
        applier.apply(
            "sample.py",
            "def calculate():\n    return 1\n",
            "def calculate():\n    return 2\n",
            start_line=1,
            end_line=2,
        )


@pytest.mark.parametrize(
    ("start_line", "end_line"),
    [
        (0, 2),
        (-1, 2),
        (3, 2),
        (1, 100),
        (1.5, 2),
    ],
)
def test_applier_rejects_invalid_line_ranges(
    tmp_path,
    start_line,
    end_line,
):
    source = tmp_path / "sample.py"
    original = "def calculate():\n    return 1\n"
    source.write_text(original, encoding="utf-8")

    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError):
        applier.apply(
            "sample.py",
            original,
            "def calculate():\n    return 2\n",
            start_line=start_line,
            end_line=end_line,
        )

    assert source.read_text(encoding="utf-8") == original


def test_applier_preserves_crlf_line_endings(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "def calculate():\r\n"
        "    return 1\r\n"
    )

    modified_target = (
        "def calculate():\n"
        "    return 2\n"
    )

    source.write_bytes(original.encode("utf-8"))

    applier = ChangeApplier(tmp_path)

    applier.apply(
        "sample.py",
        original,
        modified_target,
        start_line=1,
        end_line=2,
    )

    result = source.read_bytes()

    assert result == (
        "def calculate():\r\n"
        "    return 2\r\n"
    ).encode("utf-8")



def test_applier_cleans_up_temporary_file_on_replace_failure(
    tmp_path,
    monkeypatch,
):
    source = tmp_path / "sample.py"
    original = (
        "def calculate():\n"
        "    return 1\n"
    )
    modified_target = (
        "def calculate():\n"
        "    return 2\n"
    )

    source.write_text(original, encoding="utf-8")

    def fail_replace(source_path, target_path):
        raise OSError("Simulated replace failure")

    monkeypatch.setattr(
        "repopilot.change_applier.os.replace",
        fail_replace,
    )

    applier = ChangeApplier(tmp_path)

    with pytest.raises(OSError, match="Simulated replace failure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=1,
            end_line=2,
        )

    assert source.read_text(encoding="utf-8") == original
    assert list(tmp_path.glob(".sample.py.*.tmp")) == []



def test_applier_rejects_changed_function_scope(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "def outer():\n"
        "    marker = 1\n"
        "    def calculate():\n"
        "        return 1\n"
    )

    modified_target = (
        "def calculate():\n"
        "    return 2\n"
    )

    source.write_text(original, encoding="utf-8")
    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="target structure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=3,
            end_line=4,
        )

    assert source.read_text(encoding="utf-8") == original


def test_applier_rejects_method_moved_out_of_class(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "class First:\n"
        "    def keep(self):\n"
        "        return 1\n"
        "\n"
        "    def calculate(self):\n"
        "        return 2\n"
    )

    modified_target = (
        "def calculate(self):\n"
        "    return 3\n"
    )

    source.write_text(original, encoding="utf-8")
    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="target structure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=5,
            end_line=6,
        )

    assert source.read_text(encoding="utf-8") == original


@pytest.mark.skipif(
    os.name == "nt",
    reason="POSIX permission bits are not fully supported on Windows",
)
def test_applier_preserves_file_permissions(tmp_path):
    source = tmp_path / "sample.py"
    original = "def calculate():\n    return 1\n"
    modified_target = "def calculate():\n    return 2\n"

    source.write_text(original, encoding="utf-8")
    source.chmod(0o640)

    applier = ChangeApplier(tmp_path)

    applier.apply(
        "sample.py",
        original,
        modified_target,
        start_line=1,
        end_line=2,
    )

    assert stat.S_IMODE(source.stat().st_mode) == 0o640


def test_applier_rejects_additional_top_level_function(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "def calculate():\n"
        "    return 1\n"
    )

    modified_target = (
        "def calculate():\n"
        "    return 2\n\n"
        "def delete_all():\n"
        "    pass\n"
    )

    source.write_text(original, encoding="utf-8")
    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="target structure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=1,
            end_line=2,
        )

    assert source.read_text(encoding="utf-8") == original


def test_applier_rejects_additional_top_level_statement(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "def calculate():\n"
        "    return 1\n"
    )

    modified_target = (
        "def calculate():\n"
        "    return 2\n"
        "\n"
        "x = 100\n"
    )

    source.write_text(original, encoding="utf-8")
    applier = ChangeApplier(tmp_path)

    with pytest.raises(ValueError, match="target structure"):
        applier.apply(
            "sample.py",
            original,
            modified_target,
            start_line=1,
            end_line=2,
        )

    assert source.read_text(encoding="utf-8") == original


def test_applier_preserves_mixed_line_endings(tmp_path):
    source = tmp_path / "sample.py"

    original = (
        "def calculate():\r\n"
        "    return 1\n"
        "\n"
        "def other():\n"
        "    return 2\n"
    )

    modified_target = (
        "def calculate():\n"
        "    return 10\n"
    )

    expected = (
        "def calculate():\r\n"
        "    return 10\r\n"
        "\n"
        "def other():\n"
        "    return 2\n"
    )

    source.write_bytes(original.encode("utf-8"))

    applier = ChangeApplier(tmp_path)

    applier.apply(
        "sample.py",
        original,
        modified_target,
        start_line=1,
        end_line=2,
    )

    assert source.read_bytes() == expected.encode("utf-8")