# RepoPilot Demo Guide

## 1. Demo Objective

This demonstration presents the main capabilities of RepoPilot:

1. Analyzing a Python repository.
2. Understanding repository structure and dependencies.
3. Answering questions using repository context.
4. Generating AI-powered code change proposals.
5. Validating generated Python code and displaying unified diffs.
6. Applying approved code changes safely.
7. Rejecting proposals without modifying source files.

The demonstration uses a small example project and a local language model through LM Studio.

## 2. Prerequisites

Before starting the demonstration, make sure the following are available:

- Python 3.11 or newer.
- RepoPilot installed in its virtual environment.
- LM Studio installed.
- A compatible coding model downloaded and loaded in LM Studio.
- The LM Studio local server running on port `1235`.

The currently tested model is:

`qwen2.5-coder-3b-instruct`

## 3. Prepare the Environment

Open a terminal in the RepoPilot project directory:

```cmd
cd /d C:\Users\SHALLESS\Projects\repopilot
```

Activate the virtual environment:

```cmd
.venv\Scripts\activate
```

Make sure the project is installed:

```cmd
pip install -e .
```

## 4. Start the Local AI Model

Open LM Studio and load the Qwen coding model.

Alternatively, if the LM Studio CLI is available, run:

```cmd
lms load qwen2.5-coder-3b-instruct
lms server start --port 1235
```

The local API server should be available at:

`http://localhost:1235/v1`

Keep the server running during the demonstration.

## 5. Demonstration Scenario

### Step 1: Repository Analysis

Run:

```cmd
python -m repopilot ./examples
```

Expected behavior:

- RepoPilot scans the example repository.
- Python files are analyzed.
- Functions, classes, and imports are identified.
- Internal dependencies are resolved.
- Circular dependencies are checked.
- An analysis report is displayed.

This demonstrates the static analysis capabilities of RepoPilot.

### Step 2: Start the AI Assistant

Run:

```cmd
python -m repopilot ./examples --provider lm_studio --chat
```

RepoPilot analyzes the repository and starts the interactive assistant.

### Step 3: Ask a Question

Enter:

```text
/ask Explain how calculate_area works
```

Expected behavior:

- RepoPilot identifies the relevant function.
- The corresponding source code is selected.
- A prompt is built using the selected context.
- The local AI model generates an explanation.

### Step 4: Generate a Code Change Proposal

Enter:

```text
/change Add a check that raises ValueError when radius is negative in calculate_area
```

Expected behavior:

1. The target selector identifies `calculate_area`.
2. The assistant retrieves its source code.
3. The code generator requests a modified version from the model.
4. The generated code is checked for Python syntax validity and target structure.
5. A unified diff is generated and displayed.

An example of the expected diff is:

```diff
--- original
+++ proposed
@@ -1,2 +1,4 @@
 def calculate_area(radius):
+    if radius < 0:
+        raise ValueError("Radius cannot be negative")
     return math.pi * radius ** 2
```

The exact output may vary depending on the model response.

At this point, the original source file has not been modified.

### Step 5: Review and Apply the Proposed Change

After reviewing the diff, enter:

```text
/apply
```

Expected behavior:

1. RepoPilot checks that the source file has not changed since the proposal was created.
2. The proposed modification is inserted into the selected target.
3. The resulting Python file is validated.
4. The change is written to the original file if validation succeeds.
5. Repository analysis is refreshed.

The CLI reports the file that was modified.

This demonstrates user-approved code modification rather than automatic AI modification.

### Step 6: Rejecting a Proposal

To demonstrate the alternative workflow, generate another proposal:

```text
/change Add a docstring to calculate_area
```

After reviewing the proposed diff, enter:

```text
/reject
```

Expected behavior:

- The pending proposal is discarded.
- The original source file remains unchanged.
- No modification is applied.

This demonstrates that users remain in control of proposed changes.

### Step 7: Exit the Assistant

Enter:

```text
exit
```

## 6. Test Suite Demonstration

To demonstrate automated testing, return to the project terminal and run:

```cmd
pytest -v
```

To show code coverage:

```cmd
pytest --cov=repopilot --cov-branch --cov-report=term-missing
```

The test suite covers repository analysis, context selection, code generation, validation, proposal handling, and safe code application.

## 7. Safety and Validation

During the demonstration, highlight these points:

- Repository analysis uses static AST parsing.
- The AI receives selected source code as context.
- Generated code is validated before a proposal is returned.
- Changes are displayed as unified diffs for review.
- Source files are modified only after the user executes `/apply`.
- `/reject` discards a pending proposal.
- RepoPilot checks whether the original file changed after proposal creation.
- The resulting Python file is validated before it is written.
- Repository analysis is refreshed after a successful application.

These mechanisms reduce the risk of accidental modifications, although they do not guarantee behavioral correctness.

## 8. Troubleshooting

### LM Studio connection error

Check that:

- The model is loaded.
- The local server is running.
- The configured API address is `http://localhost:1235/v1`.
- The selected model identifier matches the loaded model.

### Invalid generated Python code

The code validator rejects generated code that does not pass its Python syntax and target-structure checks.

If this happens, retry the request or use a more precise instruction.

### File changed since proposal creation

If the source file changes after a proposal is generated, RepoPilot refuses to apply the stale proposal.

Generate a new proposal using the updated repository state.

### Assistant starts but does not respond

Check that the LM Studio server is still running and that the model has finished loading.

## 9. Suggested Presentation Order

For a short project demonstration, use this order:

1. Introduce RepoPilot and its purpose.
2. Show the modular architecture.
3. Run repository analysis.
4. Explain how repository context is selected.
5. Ask the AI a question about an existing function.
6. Generate a code change proposal.
7. Review the syntax validation and unified diff.
8. Apply the proposal using `/apply`.
9. Explain the safety checks and context refresh.
10. Briefly demonstrate `/reject`.
11. Present the automated test results and current limitations.

## 10. Expected Outcome

At the end of the demonstration, the audience should understand that RepoPilot combines static Python code analysis with local AI assistance to help developers understand existing repositories and safely apply reviewed code modifications.

RepoPilot is an AI-assisted development tool with user-controlled code application, not a fully autonomous coding agent.
