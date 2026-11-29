
from pathlib import Path

from repopilot.resolver import resolve_project_imports


def build_dependency_graph(
    project_path: str | Path,
) -> dict[str, list[str]]:
    project = Path(project_path)

    if not project.exists():
        raise FileNotFoundError("Project does not exist")

    if not project.is_dir():
        raise NotADirectoryError("Path is not a directory")

    imports = resolve_project_imports(project)

    graph = {}

    for file_path in sorted(project.rglob("*.py")):
        relative_path = file_path.relative_to(project)

        if any(
            part in {".venv", "venv", ".git", "__pycache__"}
            for part in relative_path.parts
        ):
            continue

        graph[relative_path.as_posix()] = []

    for item in imports:
        if item["status"] != "resolved":
            continue

        source = item["source_file"]
        target = item["target_file"]

        if target is None or source == target:
            continue

        if target not in graph[source]:
            graph[source].append(target)

    for dependencies in graph.values():
        dependencies.sort()

    return graph



def find_circular_dependencies(
    graph: dict[str, list[str]],
) -> list[list[str]]:
    cycles = []
    state = {}
    active_path = []
    recorded_cycles = set()

    def dfs(node: str):
        state[node] = "visiting"
        active_path.append(node)

        for neighbor in graph.get(node, []):
            neighbor_state = state.get(neighbor, "unvisited")

            if neighbor_state == "unvisited":
                dfs(neighbor)

            elif neighbor_state == "visiting":
                cycle_start = active_path.index(neighbor)
                cycle = active_path[cycle_start:] + [neighbor]

                # Normalize the cycle to avoid duplicate results.
                cycle_nodes = cycle[:-1]
                rotations = [
                    tuple(cycle_nodes[i:] + cycle_nodes[:i])
                    for i in range(len(cycle_nodes))
                ]
                normalized = min(rotations)

                if normalized not in recorded_cycles:
                    recorded_cycles.add(normalized)
                    cycles.append(cycle)

        active_path.pop()
        state[node] = "visited"

    for node in sorted(graph):
        if state.get(node, "unvisited") == "unvisited":
            dfs(node)

    return cycles

