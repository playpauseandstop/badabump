from __future__ import annotations

import dataclasses
import logging
import re
from typing import TYPE_CHECKING

from badabump.datetimes import utcnow_naive
from badabump.enums import ChangeLogTypeEnum, FormatTypeEnum

if TYPE_CHECKING:
    from collections.abc import Iterator

    from typing_extensions import Self

BREAKING_CHANGE_IN_BODY = "BREAKING CHANGE:"
BREAKING_CHANGE_IN_COMMIT_TYPE = "!"

CHANGELOG_EMPTY = "No changes since last pre-release"

COMMIT_TYPE_FEATURE = "feat"
COMMIT_TYPE_FIX = "fix"
COMMIT_TYPE_REFACTOR = "refactor"
COMMIT_TYPE_REVERT = "revert"
COMMIT_TYPE_UNKNOWN = "unknown"

COMMIT_TYPE_SUBJECT_RE = re.compile(
    r"^(?P<commit_type>[^\:]+)\: (?P<description>.+)$"
)
COMMIT_TYPE_SCOPE_RE = re.compile(
    r"^(?P<commit_type>[^\(]+)\((?P<scope>[^\)]+)\)$"
)

GIT_REVERT_RE = re.compile(r'^Revert (?P<description>".+"(?: \(#\d+\))?)$')
# Both the release and the revert may carry a squash-merge PR number.
RELEASE_REVERT_RE = re.compile(
    r'(?P<quote>"?)(?:chore: )?\d+\.\d+\.\d+'
    r"(?:(?:a|b|rc)\d+|-(?:alpha|beta|rc)\.\d+)?"
    r" Release(?: \(#\d+\))?(?P=quote)(?: \(#\d+\))?"
)

ISSUE_RE = re.compile(
    r"^(Closes|Fixes|Issue|Ref|Relates): (?P<issue>.+)$", re.M
)

FORMATTED_COMMIT_WITH_PR_RE = re.compile(
    r"^(?P<formatted_commit>.*) \(\#(?P<pr_number>\d+)\)$"
)

logger = logging.getLogger(__name__)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ConventionalCommit:
    raw_commit_type: str
    description: str

    body: str | None = None

    @property
    def clean_commit_type(self) -> str:
        commit_type = self.raw_commit_type
        if commit_type[-1] == BREAKING_CHANGE_IN_COMMIT_TYPE:
            return commit_type[:-1]
        return commit_type

    @property
    def commit_type(self) -> str:
        commit_type = self.clean_commit_type

        maybe_matched = COMMIT_TYPE_SCOPE_RE.match(commit_type)
        if maybe_matched is not None:
            return maybe_matched.groupdict()["commit_type"]

        return commit_type

    def format(  # noqa: A003
        self, format_type: FormatTypeEnum, *, ignore_footer_urls: bool = True
    ) -> str:
        prefix = ""
        if self.scope:
            prefix = f"({bold(self.scope)}) "

        if self.is_breaking_change:
            prefix = f"{bold(BREAKING_CHANGE_IN_BODY)} {prefix}"

        issues = self.issues
        if issues and ignore_footer_urls:
            issues = tuple(item for item in issues if not is_url(item))
        if issues:
            prefix = f'[{", ".join(issues)}] {prefix}'

        return f"{prefix}{self.description}"

    @classmethod
    def from_git_commit(cls, git_commit: str, *, strict: bool = True) -> Self:
        subject, *body = git_commit.splitlines()
        body_str = "\n".join(body[1:]) if body else None

        # The quoted subject may itself contain a conventional commit.
        revert = GIT_REVERT_RE.match(subject)
        if revert is not None:
            return cls(
                raw_commit_type=COMMIT_TYPE_REVERT,
                description=revert["description"],
                body=body_str,
            )

        maybe_matched = COMMIT_TYPE_SUBJECT_RE.match(subject)
        if maybe_matched is not None:
            matched_dict = maybe_matched.groupdict()
            return cls(
                raw_commit_type=matched_dict["commit_type"],
                description=matched_dict["description"].strip(),
                body=body_str,
            )

        if strict:
            raise ValueError(
                "Unable to parse git commit as conventional commit"
            )

        logger.warning(
            "WARNING: Unable to parse git commit as conventional commit: %r",
            subject,
            extra={"subject": subject},
        )
        return cls(
            raw_commit_type=COMMIT_TYPE_UNKNOWN,
            description=subject,
            body=body_str,
        )

    @property
    def is_breaking_change(self) -> bool:
        return self.raw_commit_type[-1] == BREAKING_CHANGE_IN_COMMIT_TYPE or (
            self.body is not None and BREAKING_CHANGE_IN_BODY in self.body
        )

    @property
    def issues(self) -> tuple[str, ...]:
        if self.body is None:
            return ()
        return tuple(item.strip() for _, item in ISSUE_RE.findall(self.body))

    @property
    def scope(self) -> str | None:
        commit_type = self.clean_commit_type

        maybe_matched = COMMIT_TYPE_SCOPE_RE.match(commit_type)
        if maybe_matched is not None:
            return maybe_matched.groupdict()["scope"]

        return None


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ChangeLog:
    commits: tuple[ConventionalCommit, ...]

    feature_commits: tuple[ConventionalCommit, ...] = dataclasses.field(
        init=False
    )
    fix_commits: tuple[ConventionalCommit, ...] = dataclasses.field(init=False)
    refactor_commits: tuple[ConventionalCommit, ...] = dataclasses.field(
        init=False
    )
    other_commits: tuple[ConventionalCommit, ...] = dataclasses.field(
        init=False
    )
    revert_commits: tuple[ConventionalCommit, ...] = dataclasses.field(
        init=False
    )

    def __post_init__(self) -> None:
        feature_commits: list[ConventionalCommit] = []
        fix_commits: list[ConventionalCommit] = []
        refactor_commits: list[ConventionalCommit] = []
        other_commits: list[ConventionalCommit] = []
        revert_commits: list[ConventionalCommit] = []

        for commit in self.commits:
            if commit.commit_type == COMMIT_TYPE_FEATURE:
                feature_commits.append(commit)
            elif commit.commit_type == COMMIT_TYPE_FIX:
                fix_commits.append(commit)
            elif commit.commit_type == COMMIT_TYPE_REFACTOR:
                refactor_commits.append(commit)
            elif commit.commit_type == COMMIT_TYPE_REVERT:
                if not RELEASE_REVERT_RE.fullmatch(commit.description):
                    revert_commits.append(commit)
            else:
                other_commits.append(commit)

        object.__setattr__(self, "feature_commits", tuple(feature_commits))
        object.__setattr__(self, "fix_commits", tuple(fix_commits))
        object.__setattr__(self, "refactor_commits", tuple(refactor_commits))
        object.__setattr__(self, "other_commits", tuple(other_commits))
        object.__setattr__(self, "revert_commits", tuple(revert_commits))

    def format(  # noqa: A003
        self,
        changelog_type: ChangeLogTypeEnum,
        format_type: FormatTypeEnum,
        *,
        is_pre_release: bool = False,
        ignore_footer_urls: bool = True,
        ignore_reverts: bool = False,
    ) -> str:
        is_git_commit = changelog_type == ChangeLogTypeEnum.git_commit
        is_rst = format_type == FormatTypeEnum.rst

        def format_block(
            label: str, commits: tuple[ConventionalCommit, ...]
        ) -> str | None:
            if not commits:
                return None

            header: str
            if is_rst:
                header = bold(label)
            elif is_git_commit:
                header = markdown_h2(label, git_safe=True)
            elif is_pre_release:
                header = markdown_h3(label)
            else:
                header = markdown_h2(label)

            breaking_items = format_commits(
                item for item in commits if item.is_breaking_change
            )
            regular_items = format_commits(
                item for item in commits if not item.is_breaking_change
            )
            items = "\n".join(
                item for item in (breaking_items, regular_items) if item
            )

            return "\n\n".join((header, items))

        def format_commits(commits: Iterator[ConventionalCommit]) -> str:
            return "\n".join(
                ul_li(item)
                for item in prepare_formatted_commits(
                    commits, format_type, ignore_footer_urls=ignore_footer_urls
                )
            )

        features = format_block("Features:", self.feature_commits)
        fixes = format_block("Fixes:", self.fix_commits)
        refactor = format_block("Refactoring:", self.refactor_commits)
        others = format_block("Other:", self.other_commits)

        reverts = (
            None
            if ignore_reverts
            else format_block("Reverts:", self.revert_commits)
        )

        blocks = (features, fixes, refactor, others, reverts)
        return "\n\n".join(item for item in blocks if item) or CHANGELOG_EMPTY

    @classmethod
    def from_git_commits(
        cls, git_commits: tuple[str, ...], *, strict: bool = True
    ) -> Self:
        return cls(
            commits=tuple(
                ConventionalCommit.from_git_commit(item, strict=strict)
                for item in reversed(git_commits)
            )
        )

    @property
    def has_breaking_change(self) -> bool:
        return any(item for item in self.commits if item.is_breaking_change)

    @property
    def has_minor_change(self) -> bool:
        return len(self.feature_commits) > 0

    @property
    def has_micro_change(self) -> bool:
        return len(self.feature_commits) != len(self.commits)


def bold(value: str) -> str:
    return f"**{value}**"


def in_development_header(version: str, format_type: FormatTypeEnum) -> str:
    content = f"{version} (In Development)"
    return (
        rst_h1(content)
        if format_type == FormatTypeEnum.rst
        else markdown_h1(content)
    )


def is_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def markdown_h1(value: str, *, git_safe: bool = False) -> str:
    return rst_h1(value) if git_safe else markdown_header(value, level=1)


def markdown_h2(value: str, *, git_safe: bool = False) -> str:
    return rst_h2(value) if git_safe else markdown_header(value, level=2)


def markdown_h3(value: str) -> str:
    return markdown_header(value, level=3)


def markdown_header(value: str, *, level: int) -> str:
    return f'{"#" * level} {value}'


def prepare_formatted_commits(
    commits: Iterator[ConventionalCommit],
    format_type: FormatTypeEnum,
    *,
    ignore_footer_urls: bool,
) -> list[str]:
    storage = []

    for commit in commits:
        # First, format commit as asked
        formatted_commit = commit.format(
            format_type, ignore_footer_urls=ignore_footer_urls
        )

        # Next, check whether it is already added to the storage. If previously
        # added - do nothing
        if formatted_commit in storage:
            continue

        # If not yet added, check if commit match regex "with PR"
        with_pr_matched = FORMATTED_COMMIT_WITH_PR_RE.match(formatted_commit)
        # If not matched - just append formatted commit to the storage
        if not with_pr_matched:
            storage.append(formatted_commit)
            continue

        # Now, attempt to match other commit in storage
        with_pr_data = with_pr_matched.groupdict()
        with_pr_prefix = with_pr_data["formatted_commit"]
        other_idx = -1

        for idx, other_commit in enumerate(storage):
            if other_commit.startswith(with_pr_prefix):
                other_idx = idx
                break

        # If such commit does not exist - just append formatted commit to the
        # storage
        if other_idx == -1:
            storage.append(formatted_commit)
            continue

        # Otherwise, merge commit message of other commit and current commit
        pr_number = with_pr_data["pr_number"]
        storage[other_idx] = f"{storage[other_idx][:-1]}, #{pr_number})"

    return storage


def rst_h1(value: str) -> str:
    return rst_header(value, symbol="=")


def rst_h2(value: str) -> str:
    return rst_header(value, symbol="-")


def rst_header(value: str, *, symbol: str) -> str:
    return f"{value}\n{symbol * len(value)}"


def ul_li(value: str) -> str:
    return f"- {value}"


def version_header(
    version: str,
    format_type: FormatTypeEnum,
    *,
    include_date: bool,
    is_pre_release: bool,
) -> str:
    content = version
    if include_date:
        now = utcnow_naive()
        content = f"{version} ({now.date().isoformat()})"

    is_rst = format_type == FormatTypeEnum.rst
    functions = (
        # Release -> (Markdown, RST)
        (markdown_h1, rst_h1),
        # Pre-release -> (Markdown, RST)
        (markdown_h2, rst_h2),
    )

    return functions[int(is_pre_release)][int(is_rst)](content)
