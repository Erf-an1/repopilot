
from repopilot.context import RepositoryContext


def generate_report(context: RepositoryContext) -> str:
    total_functions = 0
    total_classes = 0
    total_imports = 0

    for file_analysis in context.analysis.values():
        total_functions += len(file_analysis["functions"])
        total_classes += len(file_analysis["classes"])
        total_imports += len(file_analysis["imports"])

    total_dependencies = sum(
        len(dependencies)
        for dependencies in context.dependencies.values()
    )

    cycle_details = ""

    if context.cycles:
        for index, cycle in enumerate(context.cycles, start=1):
            cycle_path = " -> ".join(cycle)
            cycle_details += f"  Cycle {index}: {cycle_path}\n"
    else:
        cycle_details = "  No circular dependencies found\n"

    error_details = ""

    if context.errors:
        for error in context.errors:
            error_details += (
                f"  File: {error['file']}\n"
                f"  Type: {error['type']}\n"
                f"  Message: {error['message']}\n"
            )
    else:
        error_details = "  No errors found\n"

    return (
        "========== RepoPilot Analysis Report ==========\n\n"
        f"Project: {context.project_path.name}\n\n"
        "Files:\n"
        f"  Python files: {len(context.files)}\n\n"
        "Code Analysis:\n"
        f"  Functions: {total_functions}\n"
        f"  Classes: {total_classes}\n"
        f"  Imports: {total_imports}\n\n"
        "Dependencies:\n"
        f"  Internal dependencies: {total_dependencies}\n"
        f"  Circular dependencies: {len(context.cycles)}\n"
        f"{cycle_details}\n"
        "Errors:\n"
        f"  Syntax errors: {len(context.errors)}\n"
        f"{error_details}\n"
        "================================================"
    )
