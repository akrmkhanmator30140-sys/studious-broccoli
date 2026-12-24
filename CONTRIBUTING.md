# Contributing to AKRAM AI COMEDY STUDIO

Thank you for considering a contribution!

## Before you start
- Read the project README and check existing issues and pull requests.
- For a significant change, open an issue first to discuss the approach.
- Keep changes focused and explain the user-facing benefit.

## Development
1. Fork the repository and create a branch from `main`.
2. Set up Python and install dependencies:
   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Configure required environment variables locally. Use `.env.example` as a guide if present.
4. Never commit API keys, passwords, session cookies, private user data, or production configuration.
5. Make your change and run the checks relevant to the files you changed. Clearly state any checks you could not run.
6. Commit with a clear message and open a pull request against `main`.

## Pull requests
Please include:
- What changed and why.
- Screenshots or steps to reproduce for UI changes, using dummy data only.
- Checks run and their results.
- Any configuration, migration, cost, or security implications.

## Security and privacy
Do not report vulnerabilities in public issues. Follow the private reporting guidance in [SECURITY.md](SECURITY.md) if available, or contact the repository maintainer privately. Never include real credentials or personal data in an issue or pull request.

## Project principles
- Preserve existing authentication, email verification, and Owner Approval protections.
- Do not introduce privilege escalation or expose secrets.
- Keep cloud/API costs and required services documented.
- Be honest about incomplete or untested functionality.

By contributing, you agree that your contributions are provided under the repository's MIT License.
