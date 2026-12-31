# badabump

[![CalVer](https://img.shields.io/badge/calver-YY.MINOR.MICRO-22bfda)](https://calver.org)
[![Latest Version](https://img.shields.io/pypi/v/badabump.svg)](https://pypi.org/project/badabump/)
[![Python Versions](https://img.shields.io/pypi/pyversions/badabump.svg)](https://pypi.org/project/badabump/)
[![BSD License](https://img.shields.io/pypi/l/badabump.svg)](https://github.com/playpauseandstop/badabump/blob/main/LICENSE)
[![Coverage](https://coveralls.io/repos/playpauseandstop/badabump/badge.svg?branch=main&service=github)](https://coveralls.io/github/playpauseandstop/badabump)

[![CI](https://github.com/playpauseandstop/badabump/actions/workflows/ci.yml/badge.svg)](https://github.com/playpauseandstop/badabump/actions/workflows/ci.yml)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://pre-commit.com)
[![Commitizen friendly](https://img.shields.io/badge/commitizen-friendly-brightgreen.svg)](https://github.com/commitizen-tools/commitizen#integrating-with-pre-commit)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1?style=flat&labelColor=ef8336)](https://pycqa.github.io/isort/)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
[![zizmor](https://img.shields.io/badge/%F0%9F%8C%88-zizmor-white?labelColor=white)](https://zizmor.sh/)

Manage changelog and bump project version number using conventional commits from latest git tag. Support Python & JavaScript projects and CalVer & SemVer schemas. Designed to run at GitHub Actions.

- Works on [Python](https://www.python.org/) 3.10+
- BSD licensed
- Source, issues, and pull requests [on GitHub](https://github.com/playpauseandstop/badabumps)

## Reverts in the changelog

Git's `Revert "…"` subjects and conventional `revert:` commits appear in a
**Reverts** section after the other changes. Reverts of release commits such as
`Revert "chore: 1.2.3 Release (#42)"` are omitted.

To hide all reverts in the changelog file and Git release notes, set the
following in `pyproject.toml` or `.badabump.toml`. This only affects the output,
not version selection.

```toml
[tool.badabump]
changelog_ignore_reverts = true
```
