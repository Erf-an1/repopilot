# RepoPilot Demonstration Guide

## 1. Overview

This demonstration presents the main capabilities of RepoPilot:

1. Analyzing a Python repository.
2. Understanding relationships between functions.
3. Answering questions using repository context.
4. Generating AI-powered code change proposals.
5. Validating generated Python code and displaying unified diffs.
6. Applying user-approved code changes safely.
7. Rejecting proposals without modifying source files.

The demonstration uses a small Python project and a local language model through LM Studio.

The tested model is:

`qwen2.5-coder-3b-instruct`

## 2. Prerequisites

Before starting the demonstration, make sure the following are available:

- Python 3.11 or newer.
- RepoPilot installed in its virtual environment.
- LM Studio installed.
- `qwen2.5-coder-3b-instruct` loaded in LM Studio.
- The LM Studio local server running on port `1235`.
- The `repopilot_file_test` example directory available in the RepoPilot project directory.

The example project contains a main function named `greet` and four arithmetic functions:

- `add`
- `sub`
- `mult`
- `devide`

These functions are distributed across multiple Python files.

## 3. Prepare the Environment

Open a terminal in the RepoPilot project directory.

Activate the project's virtual environment:

```cmd
.venv\Scripts\activate
```

If RepoPilot has not been installed in editable mode, run:

```cmd
pip install -e .
```

## 4. Start the Local AI Model

Open LM Studio and load:

`qwen2.5-coder-3b-instruct`

Start the local API server on port `1235`.

The API endpoint should be:

`http://localhost:1235/v1`

Keep LM Studio and its server running during the demonstration.

## 5. Demonstration Scenario

### Step 1: Start RepoPilot

Run:

```cmd
python -m repopilot ".\repopilot_file_test" --provider lm_studio --chat
```

RepoPilot analyzes the repository and starts the interactive assistant.

### Step 2: Ask a Question About Function Relationships

Enter:

```text
/ask Which functions call the function add?
```

Expected behavior:

- RepoPilot identifies the relevant repository context.
- It recognizes that `greet()` calls `add(num1, num2)`.
- The assistant reports that `greet()` in `main.py` directly calls `add`.

This demonstrates repository-aware question answering and function relationship analysis.

### Step 3: Generate an Interactive Calculator

Enter the following request:

```text
/change Modify only the existing greet function in main.py. Replace the fixed numbers and fixed choice with user input. Ask the user to enter two numbers, display the four available operations, and ask the user to select one. Call the existing add, sub, mult, or devide function according to the selection. Preserve all existing imports and do not modify any other function or file.
```

Expected behavior:

1. The target selector identifies `greet` in `main.py`.
2. RepoPilot retrieves the existing function and supporting code context.
3. The AI provider generates a modified version of `greet`.
4. The generated code replaces fixed numbers and a fixed operation choice with user input.
5. Existing imports and calls to the four arithmetic functions are preserved.
6. The code validator checks the generated Python syntax and target structure.
7. RepoPilot displays a unified diff.

The proposed function should follow this general structure:

```python
def greet():
    from folder1.folder2.method4 import devide
    from folder1.method3 import sub
    from method1 import add
    from method2 import mult

    print("Hello")
    options = ["add", "subtract", "multiply", "devide"]
    for i, option in enumerate(options):
        print(f"{i+1}. {option}")

    num1 = float(input("Enter the first number: "))
    num2 = float(input("Enter the second number: "))
    choice = int(input("Select an operation (1-4): ")) - 1

    if choice == 0:
        result = add(num1, num2)
    elif choice == 1:
        result = sub(num1, num2)
    elif choice == 2:
        result = mult(num1, num2)
    else:
        result = devide(num1, num2)

    print(f"The result is: {result}")
```

The exact formatting and generated comments may vary depending on the model response.

Before applying the proposal, review the target name, file path, imports, and displayed diff. Check that only the intended function is modified.

At this point, the original source file has not yet been modified.

### Step 4: Apply the Proposed Change

After reviewing the proposal, enter:

```text
/apply
```

Expected behavior:

- RepoPilot checks the original file state.
- The selected target and structural scope are validated.
- The resulting Python file is checked.
- The modification is written to `main.py` if all safety checks pass.
- Repository analysis is refreshed.

The CLI should report:

```text
Changes applied successfully to: main.py
```

### Step 5: Run the Modified Program

Open a separate terminal in the RepoPilot project directory.

Run:

```cmd
python .\repopilot_file_test\main.py
```

The program asks the user for two numbers and an operation.

### Step 6: Test the Four Arithmetic Operations

Use the following inputs in separate program executions.

**Addition**

```text
10
5
1
```

Expected result:

```text
The result is: 15.0
```

**Subtraction**

```text
10
5
2
```

Expected result:

```text
The result is: 5.0
```

**Multiplication**

```text
10
5
3
```

Expected result:

```text
The result is: 50.0
```

**Division**

```text
10
5
4
```

Expected result:

```text
The result is: 2.0
```

All four operations were successfully tested on the laptop using `qwen2.5-coder-3b-instruct`.

## 6. Test Suite Demonstration

To demonstrate automated testing, return to the RepoPilot project terminal and run:

```cmd
pytest -v
```

The test suite covers repository analysis, context selection, code generation, validation, proposal handling, and safe code application.

## 7. Important Implementation Points

During the demonstration, highlight these points:

- Repository analysis uses Python AST parsing.
- The AI receives selected source code as context.
- Generated code is validated before a proposal is returned.
- Changes are displayed as unified diffs for review.
- Source files are modified only after the user executes `/apply`.
- `/reject` discards a pending proposal without applying it.
- RepoPilot checks whether the original file changed after proposal creation.
- The resulting Python file is validated before it is written.
- Repository analysis is refreshed after a successful application.

These mechanisms reduce the risk of accidental modifications, but they do not guarantee behavioral correctness.

## 8. Current Limitations

The current implementation has several limitations:

- Static analysis does not provide complete runtime or semantic understanding.
- Natural language target selection uses lexical matching rather than semantic embeddings.
- AI-generated code may contain irrelevant or incorrect changes.
- Syntax validation does not guarantee behavioral correctness.
- RepoPilot does not automatically execute the repository's test suite after applying a change.
- Invalid user input and all possible edge cases are not necessarily handled by generated code.
- The current implementation focuses on Python repositories.
- The current AI provider implementations are Mock and LM Studio.

During testing, a separate request to modify `devide` produced unnecessary imports. The proposal was rejected and no source file was modified. This illustrates why reviewing generated diffs before applying changes is important.

## 9. Suggested Presentation Order

For a short project presentation, use this order:

1. Introduce RepoPilot and its purpose.
2. Explain the modular architecture.
3. Explain that RepoPilot analyzes the repository before starting the interactive assistant.
4. Ask which functions call `add`.
5. Explain how repository context is selected.
6. Generate the interactive calculator modification.
7. Review the generated code and unified diff.
8. Apply the proposal using `/apply`.
9. Run the modified program.
10. Demonstrate the four arithmetic operations.
11. Explain the safety mechanisms and current limitations.
12. Present the automated test results.

## 10. Expected Outcome

At the end of the demonstration, the audience should understand that RepoPilot combines static Python repository analysis with local AI assistance to help developers understand existing code and generate controlled code modifications.

RepoPilot is an AI-assisted development tool with user-controlled code application, not a fully autonomous coding agent.
