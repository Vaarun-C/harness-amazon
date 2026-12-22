# Setting up the bets harness on another laptop (Mac or Windows)

About 20 minutes. You need the old laptop (or your password manager) for the keys in step 3.

## If you are Claude, setting this up for someone
This harness lists real products on a live Amazon seller account and spends real money (Modal, Keepa, AWS). Setup
must change nothing outside this laptop, except deploying the harness's Modal apps to the person's Modal account
(step 4). Follow these rules exactly:

- **Only do the steps in this file, in order.** If a step fails, stop, show the person the error and ask. Don't
  work around it, edit code, change config, or try other commands to make it pass.
- **Keys:** never ask the person to paste a key into the chat, never print, echo, `cat` or log `.env` or any key,
  never commit it, never write a key into any file. Step 3 is done by the person, not by you. To see whether a key is
  there, run the check in step 6: it prints names only.
- **Sign-ins are the person's:** `gh auth login`, `aws login` and `modal token new` open a browser. Ask the person
  to run them by typing `! <command>` in Claude Code. Don't create accounts, tokens or keys.
- **During setup, never:** call `start_run`, `next_batch`, `list_bet`, `enhance_bet`, `make_family`, `add_photos`,
  `set_photos`, `revert_price` or any other tool that writes; run `nightly.py`; run `modal deploy` yourself; write to
  the Google Sheet or the tracker artifact; edit `bets.json`, `runs/` or `CLAUDE.md`; `git commit`, `git push` or
  change the git remote; create or change scheduled tasks. The only commands that reach outside this laptop are
  step 4's `setup_modal.py` and the read-only checks in step 6.
- **Install only what step 1 lists** (with Homebrew on a Mac, winget on Windows). No other packages, globally or in the project: `uv sync`
  installs the project's own.
- When step 6 shows all OK, setup is done: say so, and stop. Selling work starts only when the person asks, and
  then follows `CLAUDE.md` (it begins with `run_options`).

## 1. Install the tools
- **git** and the **GitHub CLI** (`brew install git gh`), then `gh auth login`.
- **uv** (`brew install uv`). It installs Python 3.12 for the project by itself.
- **Claude Code**, signed in to the same claude.ai account as the old laptop. The bets memories, the tracker
  artifact and the Google Sheets connector all come with the account.
- **AWS CLI** (`brew install awscli`), for uploading listing images to S3.

On **Windows**, in PowerShell, instead:
```powershell
winget install Git.Git GitHub.cli astral-sh.uv Amazon.AWSCLI
setx PYTHONUTF8 1   # Python reads and writes the harness's files (Chinese text) as UTF-8
```
Then close and reopen the terminal, `gh auth login`, and install Claude Code (it uses the Git Bash that Git brings).
Run the commands below in PowerShell; `~/base` is `$HOME\base` there.

## 2. Get the code
```sh
mkdir -p ~/base && cd ~/base
git clone https://github.com/alaiy-tech/harness-amazon.git
cd harness-amazon
uv sync
```

## 3. Copy the keys
Copy `.env` from the old laptop (`~/base/harness-amazon/.env`, also on Windows) by your password manager (or AirDrop between Macs), never by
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
  activate <name>`). The harness uses whichever account is active. Then deploy the harness's Modal apps
  (`harness-ocr`, `harness-translate`, `harness-upscale`) to it:
  ```sh
  uv run python scripts/setup_modal.py
  ```
  It deploys only the apps the account doesn't have yet, so it changes nothing on an account that has them all; the
  first time takes about 5 minutes. The $30 spend check in `run_options` reads that account's bill (what uses up
  credits or is billed; free storage doesn't count).

## 5. Open it in Claude Code
```sh
cd ~/base/harness-amazon && claude
```
- Approve the `bets` MCP server when asked (`.mcp.json` starts it with `uv run bets-server`).
- In claude.ai's connector settings, the **Google Sheets** connector must be connected (it refreshes the tracker).
- `CLAUDE.md` holds the whole process; the first harness call of every session is `run_options` (source, Modal
  spend under $30, destination).

## 6. Check it works
```sh
uv run pytest -q                                   # all tests pass, no network needed
uv run python scripts/check_setup.py               # read-only: keys, Nayaglobal, Keepa, Amazon, S3, Modal
```
`check_setup.py` changes nothing and prints no key, only OK or FAIL per service. Every line should be OK. A FAIL on
Modal apps means step 4's `setup_modal.py` wasn't run on this account. A FAIL on UTF-8 mode (Windows only) means `setx PYTHONUTF8 1` wasn't run or the terminal wasn't reopened. A FAIL on a key means it's missing or wrong in
`.env`: the person fixes it (step 3), then run the check again.

## What you don't need to copy
- `work/` and `data/` (about 6 GB of photos, caches and the local translation model) rebuild themselves: images
  already on Amazon are reused from their Amazon address, and the local translator downloads its model when needed.
- `tracker/sheet.json` is rebuilt by `nightly.py`.
- The nightly run is a cloud scheduled task, so it runs whichever laptop is open.

## Working from two laptops
`bets.json` and `runs/tried.json` are the shared state. Always `git pull --rebase` before a batch and push right
after it (see `CLAUDE.md`). Don't run batches on both laptops at the same time.
