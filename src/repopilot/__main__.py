
import argparse

from repopilot.context import analyze_repository
from repopilot.report import generate_report
from repopilot.assistant import RepoPilotAssistant
from repopilot.providers.factory import get_provider


def interactive_chat(context, assistant):
    print("\nRepoPilot Assistant")
    print("Commands:")
    print("  /ask <request>    - Ask the AI a question")
    print("  /change <request> - Generate a code change proposal")
    print("  /apply            - Apply the pending change")
    print("  /reject           - Reject the pending change")
    print("  exit              - Leave the assistant\n")

    while True:
        try:
            user_request = input("You: ").strip()

            if user_request.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break

            if not user_request:
                continue

            command = user_request.lower()

            try:
                if command == "/change" or command.startswith("/change "):
                    request = user_request[len("/change"):].strip()

                    if not request:
                        print("\nUsage: /change <request>\n")
                        continue

                    result = assistant.propose_change_from_request(
                        context,
                        request,
                    )

                    print("\nProposed changes:")
                    print("=" * 50)

                    if getattr(result, "file_path", None) is not None:
                        print(f"\nFile: {result.file_path}")

                    if getattr(result, "target_name", None) is not None:
                        print(
                            f"Target: {getattr(result, 'target_type', 'unknown')} "
                            f"'{result.target_name}'"
                        )

                    original_code = getattr(result, "original_code", None)
                    if original_code is not None:
                        print("\n--- Current Code ---")
                        print(original_code)

                    modified_code = getattr(result, "modified_code", None)
                    if modified_code is not None:
                        print("\n--- Proposed Code ---")
                        print(modified_code)

                    print("\n--- Diff ---")
                    print(
                        getattr(result, "diff", None)
                        or "No changes were generated."
                    )

                    print("\n" + "-" * 50)
                    print("Original files were not modified.")
                    print("Use /apply to apply or /reject to discard.")
                    print("=" * 50 + "\n")


                elif command == "/apply":
                    applied_path = assistant.apply_pending_change(context)
                    print(
                        f"\nChanges applied successfully to: "
                        f"{applied_path}\n"
                    )

                elif command == "/reject":
                    assistant.reject_pending_change()
                    print(
                        "\nPending change rejected. "
                        "No files were modified.\n"
                    )

                elif command == "/ask" or command.startswith("/ask "):
                    request = user_request[len("/ask"):].strip()

                    if not request:
                        print("\nUsage: /ask <request>\n")
                        continue

                    response = assistant.ask(context, request)
                    print(f"\nRepoPilot: {response}\n")

                else:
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

    if not parsed_args.chat:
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
