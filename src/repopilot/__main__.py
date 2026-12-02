
import argparse

from repopilot.context import analyze_repository
from repopilot.report import generate_report
from repopilot.assistant import RepoPilotAssistant
from repopilot.providers.factory import get_provider


def interactive_chat(context, assistant):
    print("\nRepoPilot Assistant")
    print("Type 'exit' or 'quit' to leave.\n")

    while True:
        try:
            user_request = input("You: ").strip()

            if user_request.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break

            if not user_request:
                continue

            try:
                response = assistant.ask(context, user_request)
                print(f"\nRepoPilot: {response}\n")

            except Exception as error:
                print(f"\nError: {error}\n")

        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break


def main(args=None):
    parser = argparse.ArgumentParser(
        description="Analyze and interact with a Python repository."
    )

    parser.add_argument(
        "project_path",
        help="Path to the Python repository",
    )

    parser.add_argument(
        "--provider",
        choices=["mock", "lm_studio"],
        default="mock",
        help="AI provider to use (default: mock)",
    )

    parser.add_argument(
        "--chat",
        action="store_true",
        help="Start interactive AI assistant after analysis",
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

    if not parsed_args.chat:
        return 0

    try:
        provider = get_provider(parsed_args.provider)
        assistant = RepoPilotAssistant(provider)

    except Exception as error:
        print(f"Error initializing AI assistant: {error}")
        return 1

    interactive_chat(context, assistant)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
