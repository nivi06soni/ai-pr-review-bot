import logging

from anthropic import Anthropic, AnthropicError

from config import settings


logger = logging.getLogger(__name__)

CLAUDE_MODEL = "claude-sonnet-4-5"


def build_review_prompt(diff_text: str, was_truncated: bool) -> str:
    """Build a focused prompt that asks Claude for concise, actionable PR feedback."""
    truncation_note = (
        "The diff was truncated because it exceeded the configured size limit. "
        "Mention that the review may be incomplete."
        if was_truncated
        else "The full available diff is included."
    )

    return f"""
You are an experienced senior software engineer reviewing a GitHub pull request.

Review the diff for:
- Bugs and logic errors
- Security vulnerabilities
- Code quality and maintainability issues
- Missing edge cases or tests

Instructions:
- Be concise and actionable.
- Prioritize high-impact issues.
- Include file names when possible.
- Do not invent issues that are not supported by the diff.
- If no significant issues are found, say so clearly and suggest any useful tests.
- Format the answer in clean Markdown.

Context note: {truncation_note}

Pull request diff:
```diff
{diff_text}
```
""".strip()


def generate_code_review(diff_text: str, was_truncated: bool = False) -> str:
    """Send the pull request diff to Claude and return a formatted review comment."""
    client = Anthropic(api_key=settings.anthropic_api_key)
    prompt = build_review_prompt(diff_text, was_truncated)

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1200,
            temperature=0.2,
            system=(
                "You are a practical code reviewer. Focus on correctness, security, "
                "maintainability, and test coverage. Avoid generic praise."
            ),
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )
        logger.info("Claude API review request completed")

        review_text = "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()

        if not review_text:
            review_text = "No review feedback was generated."

        truncation_footer = (
            "\n\n> Note: The diff was truncated before review because it exceeded the configured size limit."
            if was_truncated
            else ""
        )

        return f"## 🤖 AI Code Review\n\n{review_text}{truncation_footer}"
    except AnthropicError as exc:
        logger.exception("Claude API error while generating review: %s", exc)
        raise
