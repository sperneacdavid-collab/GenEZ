# Copilot / AI agent instructions for this repository

This repo is currently minimal. The single tracked source file is `main.py`, which is empty. Use the steps and constraints below to be productive without making unwarranted assumptions.

- Big picture
  - Project type: Python script (single file `main.py`). No package layout, no tests, no CI, and no dependency manifests were found.
  - Primary goal for an agent: ask the human what the intended application is before implementing large features. Small, safe changes (README, basic CLI scaffolding, or a minimal test harness) are appropriate, but confirm design choices first.

- Files to inspect (source of truth)
  - `main.py` — main entry point (currently empty). Any new behavior should be added here or organized into a `src/` package if the project grows.
  - No `README.md`, `requirements.txt`, `pyproject.toml`, or `.github/workflows` were detected. If you add them, keep changes small and explain them in the PR.

- How to be useful (practical steps)
  1. If the user hasn't told you the intended feature, open a clarifying question: "What should `main.py` do? CLI service, web app, data processing?"
  2. For exploratory commits, prefer non-destructive scaffolding: add a short README, add a docstring to `main.py`, or create a `tests/test_main.py` with a disabled/skipped placeholder test describing intended behaviour.
  3. Example safe scaffold to propose or create:
     - `main.py` contains a `main()` function and a guarded entrypoint:
       ```py
       def main(argv=None):
           """Entry point — implement when behaviour is confirmed."""
           pass

       if __name__ == "__main__":
           import sys
           main(sys.argv[1:])
       ```
     - Add a one-line `README.md` describing that the project is intentionally minimal and asking the user for direction.

- Dev environment & commands (what an agent can run locally)
  - Use the user's environment: macOS + zsh. Prefer `python3` (system Python or a venv). Example quick-check command: `python3 main.py` (no arguments) — returns immediately if file is empty.
  - If you add dependencies, create `requirements.txt` or `pyproject.toml` and include install/run instructions in README.

- Project-specific conventions and constraints
  - Because no existing conventions or tests exist, do not introduce heavy opinionated frameworks (Flask, Django, etc.) without user approval.
  - Keep changes minimal and reversible. Each PR should explain why scaffolding is added and include an explicit request for user direction.

- Integration points & external services
  - None discovered. Ask before adding external services, secrets, or network calls.

- PR / commit guidance for AI agents
  - Keep a focused PR: one change / one intent (scaffold, feature, or bugfix).
  - Include rationale in PR description and list follow-up tasks for the human (e.g., "Please confirm CLI options" or "Do you want a package layout?").
  - If you modify `main.py`, add a basic smoke test or run instruction so the user can validate quickly.

- When to stop and ask the user
  - The agent must stop and ask when any design decision is unclear (application type, user-visible behavior, dependencies to add, or intended runtime environment). Do not make major structural changes without explicit confirmation.

If anything above is unclear or you'd like a different starting point (e.g., implement a CLI, a web endpoint, or a test harness), tell me which direction and I'll update this file and create the minimal code changes to match.
