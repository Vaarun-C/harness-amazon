# Setting up the bets harness on another laptop (Mac or Windows)

About 20 minutes. You need the old laptop (or your password manager) for the keys in step 3.

## If you are Claude, setting this up for someone
This harness lists real products on a live Amazon seller account and spends real money (Modal, Keepa). Setup
must change nothing outside this laptop. Follow these rules exactly:

- **Only do the steps in this file, in order.** If a step fails, stop, show the person the error and ask. Don't
  work around it, edit code, change config, or try other commands to make it pass.
- **Keys:** never ask the person to paste a key into the chat, never print, echo, `cat` or log `.env` or any key,
  never commit it, never write a key into any file. Step 3 is done by the person, not by you. To see whether a key is
  there, run the check in step 5: it prints names only.
- **Sign-ins are the person's:** `gh auth login` opens a browser. Ask the person
  to run them by typing `! <command>` in Claude Code. Don't create accounts, tokens or keys.
- **During setup, never:** call `start_run`, `next_batch`, `list_bet`, `enhance_bet`, `make_family`, `add_photos`,
  `set_photos`, `revert_price` or any other tool that writes; run `nightly.py`; run `scripts/setup_modal.py`, `scripts/setup_upload.py`, `scripts/setup_bets.py` or `modal deploy`; write to
  the Google Sheet or the tracker artifact; edit `runs/` or `CLAUDE.md`; `git commit`, `git push` or
  change the git remote; create or change scheduled tasks. The only commands that reach
  outside this laptop are the read-only checks in step 5.
- **Install only what step 1 lists** (with Homebrew on a Mac, winget on Windows). No other packages, globally or in the project: `uv sync`
  installs the project's own.
- When step 5 shows all OK, setup is done: say so, and stop. Selling work starts only when the person asks, and
  then follows `CLAUDE.md` (it begins with `run_options`).

## 1. Install the tools
- **git** and the **GitHub CLI** (`brew install git gh`), then `gh auth login`.
- **uv** (`brew install uv`). It installs Python 3.12 for the project by itself.
- **Claude Code**, signed in to the same claude.ai account as the old laptop. The bets memories, the tracker
  artifact and the Google Sheets connector all come with the account.

On **Windows**, in PowerShell, instead:
```powershell
winget install Git.Git GitHub.cli astral-sh.uv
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
| `CJ_API_KEY` | Optional: only to source new products from CJ Dropshipping (`run_options` says how to get it) |
| `KEEPA_API_KEY` | Keepa (Amazon.in demand) |
| `ESHWAR_CLIENT_ID`, `ESHWAR_CLIENT_SECRET`, `ESHWAR_REFRESH_TOKEN`, `ESHWAR_SELLER_ID` | Amazon SP-API for the eshwar seller account |
| `UPLOAD_URL`, `UPLOAD_KEY` | Endpoint that stores listing images for Amazon, and its secret key (a Lambda, `upload_lambda/`; `scripts/setup_upload.py` made it, once for all laptops: don't run it in setup) |
| `BETS_URL`, `BETS_KEY` | Endpoint that reads and saves the bets, and its secret key: whoever has it can change any bet (`bets_lambda/`; `scripts/setup_bets.py` made it, once for all laptops: don't run it in setup) |
| `MODAL_URL`, `MODAL_KEY` | Endpoint that runs the harness's photo work on Modal, and its secret key (a Lambda that holds the Modal token, `modal_lambda/`; `scripts/setup_modal.py` made it, once for all laptops: don't run it in setup) |
| `OPENROUTER_API_KEY` | Optional: only for `ai_edit`, not set up yet |

## 4. Open it in Claude Code
```sh
cd ~/base/harness-amazon && claude
```
- Approve the `bets` MCP server when asked (`.mcp.json` starts it with `uv run bets-server`).
- In claude.ai's connector settings, the **Google Sheets** connector must be connected (it refreshes the tracker).
- `CLAUDE.md` holds the whole process; the first harness call of every session is `run_options` (source, Modal
  spend under $30, destination).

## 5. Check it works
```sh
uv run pytest -q                                   # all tests pass, no network needed
uv run python scripts/check_setup.py               # read-only: keys, Nayaglobal, Keepa, Amazon, image upload, Modal
```
`check_setup.py` changes nothing and prints no key, only OK or FAIL per service. Every line should be OK. A FAIL on
Modal apps means the Modal account in use lacks them: tell Varun. A FAIL on UTF-8 mode (Windows only) means `setx PYTHONUTF8 1` wasn't run or the terminal wasn't reopened. A FAIL on a key means it's missing or wrong in
`.env`: the person fixes it (step 3), then run the check again.

## What you don't need to copy
- `work/` and `data/` (about 6 GB of photos, caches and the local translation model) rebuild themselves: images
  already on Amazon are reused from their Amazon address, and the local translator downloads its model when needed.
- `tracker/sheet.json` is rebuilt by `nightly.py`.
- The nightly run is a cloud scheduled task, so it runs whichever laptop is open.

## Working from two laptops
Bets are shared live (S3, behind a Lambda), so both laptops and the nightly run can work at once. Give each batch its own
search terms: two batches on the same term at the same moment can be handed the same products.
