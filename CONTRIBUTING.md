# Contributing

Start with a small reproducible example. Use a disposable desktop and synthetic data. Report security issues privately as described in [SECURITY.md](SECURITY.md).

Fork the repository, branch from main and keep each change focused. See [AGENTS.md](AGENTS.md) for recorder and packaging paths. Edit the source under integrations/rpa-mcp and sample-rpa. Keep generated bundles and personal recordings out of commits.

Run `python3 -m unittest discover -s tests -p 'test_*.py'` and `git diff --check`. For launcher changes, follow the [OpenBot discovery check](docs/integrations/openbot/README.md) with an empty workspace. Include OS, Python version, test results and skipped checks in the pull request. For UI changes, use redacted screenshots. Explain permission changes and rollback steps.
