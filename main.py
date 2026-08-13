import json
import hashlib
import hmac
import logging
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, status
from pydantic import ValidationError

from ai_review import generate_code_review
from config import settings
from github_utils import fetch_pull_request_diff, post_pull_request_comment


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="GitHub PR Review Bot")


@app.get("/")
async def health_check() -> dict[str, str]:
    """Return a simple health check response for local checks and Render probes."""
    return {"status": "running"}


def verify_github_signature(payload_body: bytes, signature_header: str | None) -> bool:
    """Validate GitHub's HMAC SHA-256 signature using the configured webhook secret."""
    if not settings.github_webhook_secret:
        logger.warning("GITHUB_WEBHOOK_SECRET is not configured")
        return False

    if not signature_header:
        logger.warning("Missing X-Hub-Signature-256 header")
        return False

    expected_signature = (
        "sha256="
        + hmac.new(
            settings.github_webhook_secret.encode("utf-8"),
            payload_body,
            hashlib.sha256,
        ).hexdigest()
    )

    return hmac.compare_digest(expected_signature, signature_header)


def should_review_pull_request(event: str | None, payload: dict[str, Any]) -> bool:
    """Decide whether this webhook event should trigger an AI code review."""
    if event != "pull_request":
        logger.info("Ignoring unsupported GitHub event: %s", event)
        return False

    action = payload.get("action")
    if action not in {"opened", "synchronize"}:
        logger.info("Ignoring pull_request action: %s", action)
        return False

    return True


def extract_pull_request_context(payload: dict[str, Any]) -> tuple[str, int]:
    """Validate and extract the repository name and PR number from a webhook payload."""
    try:
        repository_full_name = payload["repository"]["full_name"]
        pull_request_number = payload["pull_request"]["number"]
    except KeyError as exc:
        raise ValueError(f"Missing required payload field: {exc}") from exc

    if not isinstance(repository_full_name, str) or "/" not in repository_full_name:
        raise ValueError("Invalid repository.full_name in webhook payload")

    if not isinstance(pull_request_number, int):
        raise ValueError("Invalid pull_request.number in webhook payload")

    return repository_full_name, pull_request_number


@app.post("/webhook")
async def github_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
    x_hub_signature_256: str | None = Header(
        default=None,
        alias="X-Hub-Signature-256",
    ),
) -> dict[str, str]:
    """Receive GitHub webhooks, review eligible PRs, and comment on the PR."""
    try:
        payload_body = await request.body()

        if not verify_github_signature(payload_body, x_hub_signature_256):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid GitHub webhook signature",
            )

        try:
            payload = json.loads(payload_body)
        except json.JSONDecodeError as exc:
            logger.warning("Received malformed JSON payload: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed JSON payload",
            ) from exc

        if not isinstance(payload, dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Webhook payload must be a JSON object",
            )

        logger.info(
            "Received GitHub event=%s action=%s",
            x_github_event,
            payload.get("action"),
        )

        if not should_review_pull_request(x_github_event, payload):
            return {"status": "ignored"}

        try:
            repository_full_name, pull_request_number = extract_pull_request_context(payload)
        except ValueError as exc:
            logger.warning("Invalid pull request webhook payload: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        diff_text, was_truncated = fetch_pull_request_diff(
            repository_full_name,
            pull_request_number,
        )
        logger.info(
            "Fetched diff for %s#%s, truncated=%s",
            repository_full_name,
            pull_request_number,
            was_truncated,
        )

        review_markdown = generate_code_review(diff_text, was_truncated)
        logger.info(
            "Generated AI review for %s#%s",
            repository_full_name,
            pull_request_number,
        )

        post_pull_request_comment(
            repository_full_name,
            pull_request_number,
            review_markdown,
        )
        logger.info(
            "Posted AI review comment on %s#%s",
            repository_full_name,
            pull_request_number,
        )
    except HTTPException:
        raise
    except ValidationError as exc:
        logger.warning("Configuration validation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server configuration is invalid",
        ) from exc
    except Exception as exc:
        logger.exception("Failed to process pull request webhook: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process pull request review",
        ) from exc

    return {"status": "review_posted"}
