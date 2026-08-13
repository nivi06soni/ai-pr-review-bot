import logging

from github import Github, GithubException

from config import settings


logger = logging.getLogger(__name__)


def get_github_client() -> Github:
    """Create an authenticated PyGithub client using the GitHub token from env."""
    return Github(settings.github_token)


def fetch_pull_request_diff(
    repository_full_name: str,
    pull_request_number: int,
) -> tuple[str, bool]:
    """Fetch changed-file patches from a pull request and combine them into one diff."""
    try:
        github_client = get_github_client()
        repo = github_client.get_repo(repository_full_name)
        pull_request = repo.get_pull(pull_request_number)

        diff_parts: list[str] = []
        for changed_file in pull_request.get_files():
            patch = changed_file.patch or ""
            diff_parts.append(
                "\n".join(
                    [
                        f"File: {changed_file.filename}",
                        f"Status: {changed_file.status}",
                        f"Additions: {changed_file.additions}, Deletions: {changed_file.deletions}",
                        "Patch:",
                        patch if patch else "[No textual patch available for this file]",
                    ]
                )
            )

        full_diff = "\n\n---\n\n".join(diff_parts)

        # Large pull requests can exceed LLM context limits. This keeps the example
        # predictable for deployment; a production bot could chunk and merge reviews.
        if len(full_diff) > settings.max_diff_chars:
            return full_diff[: settings.max_diff_chars], True

        return full_diff, False
    except GithubException as exc:
        logger.exception(
            "GitHub API error while fetching diff for %s#%s: %s",
            repository_full_name,
            pull_request_number,
            exc,
        )
        raise


def post_pull_request_comment(
    repository_full_name: str,
    pull_request_number: int,
    review_markdown: str,
) -> None:
    """Post the generated markdown review as an issue comment on the pull request."""
    try:
        github_client = get_github_client()
        repo = github_client.get_repo(repository_full_name)
        issue = repo.get_issue(number=pull_request_number)
        issue.create_comment(review_markdown)
    except GithubException as exc:
        logger.exception(
            "GitHub API error while posting comment to %s#%s: %s",
            repository_full_name,
            pull_request_number,
            exc,
        )
        raise
