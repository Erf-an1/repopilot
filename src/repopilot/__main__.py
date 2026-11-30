
import argparse

from repopilot.context import analyze_repository
from repopilot.report import generate_report


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Analyze a Python repository."
    )

    parser.add_argument(
        "project_path",
        help="Path to the Python repository",
    )

    parsed_args = parser.parse_args(args)

    print("Analyzing repository...")

    try:
        context = analyze_repository(parsed_args.project_path)

    except (FileNotFoundError, NotADirectoryError) as error:
        print(f"Error: {error}")
        return 1

    report = generate_report(context)

    print(report)
    print("Analysis completed successfully.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
