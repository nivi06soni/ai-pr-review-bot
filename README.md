<<<<<<< HEAD
﻿# GitHub PR Review Bot

An automated pull request review bot built with FastAPI, PyGithub, and the Anthropic Claude API. It receives GitHub pull request webhooks, fetches changed-file patches, asks Claude to review the diff, and posts the review back to the PR as a Markdown comment.

## Architecture

```text
GitHub PR event
  -> POST /webhook
  -> Verify GitHub HMAC signature
  -> Fetch PR changed-file patches with PyGithub
  -> Send diff to Claude API
  -> Post "AI Code Review" comment on the PR
```

## Project Structure

```text
.
|-- main.py            # FastAPI app, health check, webhook endpoint, signature validation
|-- github_utils.py    # GitHub API helpers for fetching PR diffs and posting comments
|-- ai_review.py       # Claude prompt construction and review generation
|-- config.py          # Environment variable loading and validation
|-- requirements.txt   # Python dependencies
|-- .env.example       # Environment variable template
|-- setup.bat          # Windows setup helper
|-- setup.sh           # macOS/Linux setup helper
|-- render.yaml        # Render.com deployment configuration
`-- .gitignore
```

## Requirements

- Python 3.11+
- GitHub repository admin access to create a webhook
- GitHub Personal Access Token
- Anthropic API key
- ngrok for local webhook testing

## Quick Setup

On Windows:

```powershell
setup.bat
```

On macOS or Linux:

```bash
chmod +x setup.sh
./setup.sh
```

Then fill in `.env`:

```env
GITHUB_TOKEN=your_real_github_token
ANTHROPIC_API_KEY=your_real_anthropic_key
GITHUB_WEBHOOK_SECRET=your_random_webhook_secret
MAX_DIFF_CHARS=60000
```

## Local Testing Guide

1. How to run the server locally with uvicorn

   Activate your virtual environment, then run:

   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

   On Windows PowerShell:

   ```powershell
   .\venv\Scripts\Activate.ps1
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

   Confirm the health check works:

   ```bash
   curl http://localhost:8000/
   ```

2. How to install and run ngrok to expose localhost

   Install ngrok from `https://ngrok.com/download`, then authenticate it with the command shown in your ngrok dashboard.

   Start a public tunnel to your local FastAPI server:

   ```bash
   ngrok http 8000
   ```

   Copy the HTTPS forwarding URL, for example:

   ```text
   https://abc123.ngrok-free.app
   ```

3. How to create a GitHub Personal Access Token with the correct scopes (repo access)

   For a classic token:

   - Go to GitHub `Settings -> Developer settings -> Personal access tokens -> Tokens (classic)`.
   - Click `Generate new token`.
   - Select `repo` for private repositories, or `public_repo` for public-only repositories.
   - Generate the token and set it as `GITHUB_TOKEN` in `.env`.

   For a fine-grained token:

   - Go to GitHub `Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens`.
   - Choose the repository the bot will review.
   - Grant `Contents: Read`, `Pull requests: Read`, `Issues: Read and write`, and `Metadata: Read`.
   - Generate the token and set it as `GITHUB_TOKEN` in `.env`.

4. How to create a GitHub webhook pointing to the ngrok URL, including which event type to select (Pull requests) and where to set the webhook secret

   - In your GitHub repository, go to `Settings -> Webhooks -> Add webhook`.
   - Set `Payload URL` to your ngrok URL plus `/webhook`, for example `https://abc123.ngrok-free.app/webhook`.
   - Set `Content type` to `application/json`.
   - Set `Secret` to the same value you placed in `GITHUB_WEBHOOK_SECRET`.
   - Choose `Let me select individual events`.
   - Select `Pull requests`.
   - Ensure `Active` is checked, then save the webhook.

5. How to test it by opening a real pull request on a test repository

   Create a test branch, make a small code change, push it, and open a pull request. The bot reviews pull request actions `opened` and `synchronize`, so it should also run again when you push another commit to the PR branch.

6. How to check GitHub's "Recent Deliveries" log under webhook settings to debug failed webhook calls

   In the repository, go to `Settings -> Webhooks`, click your webhook, and open `Recent Deliveries`. Select a delivery to inspect the request headers, request body, response status, and response body. A successful bot response should usually return `200` with `{"status":"review_posted"}` or `{"status":"ignored"}`.

7. How to check local server logs to debug errors

   Watch the terminal running uvicorn. The app logs received webhook events, ignored events, diff fetching, Claude review generation, comment posting, and exceptions. If something fails, compare the uvicorn logs with the matching GitHub `Recent Deliveries` response.

## Deploy on Render

This project includes `render.yaml` for Render's free tier.

1. Push this project to GitHub.
2. In Render, create a new Blueprint or Web Service from the repository.
3. Use these settings if creating the service manually:
   - Environment: `Python`
   - Plan: `Free`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables in Render:
   - `GITHUB_TOKEN`
   - `ANTHROPIC_API_KEY`
   - `GITHUB_WEBHOOK_SECRET`
   - `MAX_DIFF_CHARS`
5. After deployment, copy your Render service URL.
6. Set your GitHub webhook Payload URL to:

   ```text
   https://your-render-service.onrender.com/webhook
   ```

## Troubleshooting

### Webhook signature verification failing

- Confirm the GitHub webhook `Secret` exactly matches `GITHUB_WEBHOOK_SECRET`.
- Make sure the webhook uses `application/json`.
- Restart the local server after changing `.env`.
- Check that GitHub is sending the `X-Hub-Signature-256` header in `Recent Deliveries`.

### GitHub API rate limit errors

- Use an authenticated token, not anonymous GitHub API access.
- Check whether the token is shared by other tools or scripts.
- Wait for the rate limit window to reset, or reduce repeated test deliveries.
- For larger usage, consider a GitHub App installation token instead of a personal token.

### Claude API errors (invalid key, rate limits)

- Confirm `ANTHROPIC_API_KEY` is copied correctly.
- Check your Anthropic account billing and API access.
- If rate limited, wait and retry with a smaller PR.
- Review local logs for the exact Claude API exception.

### PR diff too large / token limit exceeded

- The app truncates diffs using `MAX_DIFF_CHARS`, defaulting to `60000`.
- Lower `MAX_DIFF_CHARS` if Claude rejects large requests.
- Raise `MAX_DIFF_CHARS` cautiously if you have enough model context available.
- For production use, replace truncation with chunking and combine the review results.

## Security Notes

- Never commit `.env` or real API keys.
- GitHub webhook signatures are verified with `X-Hub-Signature-256`.
- Use a least-privilege GitHub token whenever possible.
- Rotate tokens immediately if they are exposed.

## Example Review Comment

```markdown
## AI Code Review

### Findings

- `app/auth.py`: The new token validation path does not handle expired tokens. Add an explicit expiration check and a test for expired credentials.
- `api/users.py`: Consider validating the request payload before writing to the database to avoid inconsistent user records.
```
=======
# ai-pr-review-bot
>>>>>>> 65f676d220439bbfd9bd5dca504eba5ea3ffa94f
