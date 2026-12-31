from __future__ import annotations

from typing import TYPE_CHECKING

from badabump import __app__
from badabump.enums import FormatTypeEnum, ProjectTypeEnum, VersionTypeEnum

if TYPE_CHECKING:
    from badabump.annotations import DictStrStr


CHANGELOG_UPPER = "CHANGELOG"
CHANGELOG_LOWER = CHANGELOG_UPPER.lower()

DEFAULT_CHANGELOG_FILE_INCLUDE_DATE = True
DEFAULT_CHANGELOG_FORMAT_TYPE_FILE = FormatTypeEnum.markdown
DEFAULT_CHANGELOG_FORMAT_TYPE_GIT = FormatTypeEnum.markdown
DEFAULT_CHANGELOG_IGNORE_FOOTER_URLS = True
DEFAULT_CHANGELOG_IGNORE_REVERTS = False
DEFAULT_PROJECT_TYPE = ProjectTypeEnum.python
DEFAULT_TAG_FORMAT = "v{version}"
DEFAULT_TAG_SUBJECT_FORMAT = "{version} Release"
DEFAULT_PR_BRANCH_FORMAT = f"chore/release-{DEFAULT_TAG_FORMAT}"
DEFAULT_PR_TITLE_FORMAT = f"chore: {DEFAULT_TAG_SUBJECT_FORMAT}"
DEFAULT_VERSION_TYPE = VersionTypeEnum.calver
DEFAULT_STRICT_MODE = False

DEFAULT_CALVER_SCHEMA = DEFAULT_VERSION_SCHEMA = "YY.MINOR.MICRO"
DEFAULT_SEMVER_SCHEMA = "MAJOR.MINOR.PATCH"

DEFAULT_POST_BUMP_HOOK: dict[ProjectTypeEnum, DictStrStr] = {
    ProjectTypeEnum.python: {
        "uv.lock": "uv sync",
    },
    ProjectTypeEnum.javascript: {
        "package-lock.json": "npm install",
        "yarn.lock": "yarn install",
    },
}

INITIAL_RELEASE_COMMIT = "feat: Initial release"
INITIAL_PRE_RELEASE_COMMIT = "feat: Initial pre-release"

FILE_CONFIG_TOML = f".{__app__}.toml"
FILE_PACKAGE_JSON = "package.json"
FILE_PYPROJECT_TOML = "pyproject.toml"
