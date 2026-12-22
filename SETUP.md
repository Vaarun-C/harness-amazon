# Setting up the bets harness on another laptop

About 20 minutes. You need the old laptop (or your password manager) for the keys in step 3.

## 1. Install the tools
- **git** and the **GitHub CLI** (`brew install git gh`), then `gh auth login`.
- **uv** (`brew install uv`). It installs Python 3.12 for the project by itself.
- **Claude Code**, signed in to the same claude.ai account as the old laptop. The bets memories, the tracker
  artifact and the Google Sheets connector all come with the account.
- **AWS CLI** (`brew install awscli`), for uploading listing images to S3.

## 2. Get the code
```sh
mkdir -p ~/base && cd ~/base
git clone https://github.com/Vaarun-C/harness-amazon.git
cd harness-amazon
uv sync
```

## 3. Copy the keys
Copy `.env` from the old laptop (`~/base/harness-amazon/.env`) by AirDrop or your password manager, never by
email, chat or git. It is git-ignored. It holds:

| Key | What it is |
|---|---|
| `NAYAGLOBAL_API_KEY` | Nayaglobal supplier API |
| `KEEPA_API_KEY` | Keepa (Amazon.in demand) |
| `ESHWAR_CLIENT_ID`, `ESHWAR_CLIENT_SECRET`, `ESHWAR_REFRESH_TOKEN`, `ESHWAR_SELLER_ID` | Amazon SP-API for the eshwar seller account |
| `S3_BUCKET` | Bucket (ap-south-1) that holds listing images for Amazon |
| `OPENROUTER_API_KEY` | Optional: only for `ai_edit`, not set up yet |

## 4. Sign in to AWS and Modal
- **AWS:** `aws login` (or `aws configure`) as the same IAM user, region `ap-south-1`. `aws s3 ls s3://<S3_BUCKET>`
  should list the bucket.
- **Modal:** sign in to any Modal account with `uv run modal token new` (or pick one with `uv run modal profile
  activate <name>`). The harness uses whichever account is active. If that account doesn't have `harness-ocr`,
  `harness-translate` and `harness-upscale` yet, the first photo batch deploys them by itself (a few minutes once).
  The $30 spend check in `run_options` reads that account's bill.

## 5. Open it in Claude Code
```sh
cd ~/base/harness-amazon && claude
```
- Approve the `bets` MCP server when asked (`.mcp.json` starts it with `uv run python server.py`).
- In claude.ai's connector settings, the **Google Sheets** connector must be connected (it refreshes the tracker).
- `CLAUDE.md` holds the whole process; the first harness call of every session is `run_options` (source, Modal
  spend under $30, destination).

## 6. Check it works
```sh
uv run pytest -q                                   # all tests pass, no network needed
uv run python scripts/call.py run_options '{}'     # sources, Modal spend, destinations
uv run python scripts/call.py bets_summary '{}'    # reads bets.json
```
`run_options` checks Modal and `bets_summary` reads the bets. A Nayaglobal, Keepa or Amazon call (for example
`uv run python nightly.py`) checks the keys.

## What you don't need to copy
- `work/` and `data/` (about 6 GB of photos, caches and the local translation model) rebuild themselves: images
  already on Amazon are reused from their Amazon address, and the local translator downloads its model when needed.
- `tracker/sheet.json` is rebuilt by `nightly.py`.
- The nightly run is a cloud scheduled task, so it runs whichever laptop is open.

## Working from two laptops
`bets.json` and `runs/tried.json` are the shared state. Always `git pull --rebase` before a batch and push right
after it (see `CLAUDE.md`). Don't run batches on both laptops at the same time.
