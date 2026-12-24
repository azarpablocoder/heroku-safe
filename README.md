# Heroku CLI Helper (`heroku.py`)

A small Python script that checks your Heroku login, shows account status, lists your Heroku apps, and downloads a selected app's source code and debugging data into a local folder.

If this project is useful, [Star this repository](https://github.com/azarpablocoder/heroku-safe) or [Fork it](https://github.com/azarpablocoder/heroku-safe/fork).

> **Education Use Only Policy**
>
> This project is provided for educational and personal learning purposes only. It is intended to help you understand how to work with the Heroku CLI, app configuration, logs, webhooks, and domains in your own Heroku account.
>
> Do not use this tool to access accounts, apps, data, or credentials you do not own or do not have explicit permission to manage. You are responsible for complying with Heroku's terms, applicable laws, and your organization's policies. The author provides this project as-is, without warranty.

## Disclaimer — Owner Is Not Responsible

The repository owner, author, and contributors provide this project **strictly for educational use, "as is", without any warranty or guarantee of any kind**. By using, copying, modifying, or distributing this project, you accept full responsibility for your actions and their consequences.

**The owner is not responsible for, and will not be liable for, any of the following:**

- **Misuse or unauthorized access** — using this script against accounts, apps, repositories, logs, config vars, or credentials you do not own or do not have explicit written permission to access.
- **Account or service consequences** — account suspension, removal, API key revocation, rate limiting, or loss of access caused by Heroku, Salesforce, GitHub, or any other provider.
- **Data loss or exposure** — loss, corruption, deletion, leakage, or unauthorized disclosure of source code, `.env` files, API keys, tokens, database credentials, logs, or any other downloaded data, whether on your local machine or elsewhere.
- **Security of your environment** — malware, misconfiguration, weak passwords, exposed secrets, or compromised local/system security related to how you run or store this tool and its outputs.
- **Third-party changes or failures** — changes to the Heroku CLI, Heroku API, Git hosting, buildpacks, webhooks, domains, or network outages that cause commands to fail or behave differently than documented.
- **Legal or policy violations** — claims, fines, penalties, or damages arising from violations of Heroku's Terms of Service, Salesforce policies, GitHub policies, your employer's/organization's rules, or any applicable local, national, or international law.
- **Indirect or consequential damages** — lost profits, business interruption, downtime, reputational harm, or any direct, indirect, incidental, special, exemplary, or punitive damages, even if the owner was advised of the possibility of such damages.
- **Forks and modified copies** — anything done by third parties who fork, edit, or redistribute this code; the owner does not control, endorse, or maintain those copies.

**Your responsibilities when using this project:**

1. Use it only for learning and for apps/accounts you own or are explicitly authorized to manage.
2. Keep your Heroku API key, `.env`, `log.txt`, `webhook.txt`, and `domains.txt` private; never commit or share them.
3. Delete downloaded sensitive files when they are no longer needed.
4. Comply with all applicable provider terms and laws, and stop using the tool if your provider or organization prohibits it.
5. Review and verify any modified or forked version before running it — you are responsible for your own modifications.

**Additional notes:**

- There is **no obligation** for the owner to provide support, bug fixes, updates, security patches, or maintenance.
- This project is **unofficial** and is not affiliated with, endorsed by, or sponsored by Heroku or Salesforce. "Heroku" is a trademark of Salesforce, Inc.
- The warranty and liability disclaimers in the [`LICENSE`](LICENSE) (MIT License) also apply; this section explains them in plain language and does not add any warranty or liability on the owner.

## How to secure / recover your Heroku account from a hacker

If you suspect your Heroku account was accessed by someone else, act quickly and treat **all** credentials the account could see as compromised. Do these steps from a trusted device and network:

### Immediate account cleanup

1. **Delete all User API Authorizations from the Dashboard** — open [Account Settings](https://dashboard.heroku.com/account) → **Authorizations**, and revoke every entry you don't recognize (ideally revoke all of them and re-create only what you need). If you are a team admin, also check **Team Authorizations** on the team's **Settings** tab.
2. **Check if unknown 2FA / MFA authentication methods were added** — in Account Settings, open **Manage Multi-Factor Authentication**. Verify every authenticator app, security key, recovery code, or phone/SMS number; **remove any method you do not recognize** and add your own trusted methods.
3. **Change both your email and password immediately, at least 4–5 times at intervals** (for example, every few hours or once per day for several days). Repeating the change helps invalidate stale sessions, tokens, and any credentials the attacker may have captured. Use a strong, unique password from a password manager.
4. **Regenerate your personal API key** in Account Settings → **API Key → Regenerate**, and clear stale local CLI credentials (`HEROKU_NETRC_WRITE=true heroku logout`, or remove the `heroku-cli` keychain entry / `~/.netrc` lines for `api.heroku.com` and `git.heroku.com`).
5. **Destroy all active OAuth sessions** (`heroku sessions`, then `heroku sessions:destroy <id>` for each session) and revoke any remaining authorizations (`heroku authorizations:revoke <id>`). There is no single bulk "revoke everything" API — each ID must be removed individually, and none of these steps alone guarantees full safety.
6. **After taking back the account, do not start adding apps immediately** — wait **at least 2–3 days** before creating apps, deploying code, or adding integrations, while monitoring for renewed unauthorized activity.

### Also check and rotate these (often missed)

- **Rotate app secrets:** assume every config var the account could read is compromised — `DATABASE_URL`, API keys, tokens, signing keys, webhook secrets, OAuth client secrets. Rotate database credentials (`heroku pg:credentials:rotate`) and any add-on credentials.
- **Inspect apps, collaborators, and access:** check `heroku apps`, `heroku access -a <app>` / `heroku members`, and remove unknown collaborators or team members. Look for apps you did not create.
- **Inspect SSH keys:** run `heroku keys`; remove any unknown key with `heroku keys:remove`.
- **Inspect webhooks and domains:** run `heroku webhooks -a <app>` and `heroku domains -a <app>`; delete unknown webhooks or domains that could exfiltrate data or redirect traffic.
- **Inspect deploys, builds, and dynos:** check `heroku releases -a <app>`, `heroku builds -a <app>`, and `heroku ps -a <app>` for unauthorized releases, buildpacks, or running processes.
- **Check connected GitHub repos / CI / pipelines:** remove unknown GitHub integrations, deploy keys, pipelines, review apps, and secrets in CI systems that had Heroku access.
- **Review activity and billing:** check Dashboard activity/audit logs (Enterprise accounts have Audit Logs), `/account` `last_login`, recent invoices, payment methods, and usage spikes. Remove unknown credit cards and consider setting spending limits or contacting Heroku/Salesforce support to freeze billing.
- **Enable strong MFA everywhere:** register multiple trusted verification methods (authenticator app + security key, with recovery codes stored offline); avoid SMS if possible. Use MFA on your email account too — email takeover can reset Heroku access.
- **Clean up downloaded debugging files:** this script's `.env`, `accounts.txt`, `log.txt`, `webhook.txt`, `domains.txt`, and `slug.tar.gz` can contain secrets and live tokens. Keep them private, never commit or share them, and delete them when done.

> **Important:** All of these methods are precautions, **not a guarantee of full safety**. A determined attacker with access to your email, device, or recovery codes may still regain entry. If you cannot recover the account or see ongoing unauthorized activity, contact Heroku/Salesforce Support immediately.

## What the script does

When you run `heroku.py`, it:

1. **Checks prerequisites** — confirms the `heroku` CLI is installed.
2. **Checks login status** — runs `heroku auth:whoami`.
   - If you are already logged in, it shows your account email.
   - If you are not logged in, it offers an interactive API-key login (see [Login behavior](#login-behavior)).
3. **Shows account status** (displayed below your username):
   - **2FA status** — from `heroku twofactor`.
   - **SSH key status** — from `heroku keys --json` (shows whether keys are configured and lists key labels).
4. **Lists your apps** — fetches app names with `heroku apps --json` and displays them as a numbered list.
5. **Downloads the selected app(s)** — for each app you choose, it creates a local folder, clones the app's Heroku Git repository, and saves config vars, logs, webhooks, and domain information for debugging.

## Prerequisites

- **Python 3** (the script uses `python3` and the standard library only).
- **Heroku CLI** installed and available on your `PATH` (`heroku` command).
  - Install: <https://devcenter.heroku.com/articles/heroku-cli>
- **Git** installed and available on your `PATH` (`git` command), required to download app code.
- A Heroku account with access to the apps you want to inspect.

## How to use

1. Open a terminal in the directory where you want app folders to be created.
2. Run the script:

   ```bash
   python3 /path/to/heroku.py
   ```

   Or, if you are in this repository:

   ```bash
   python3 heroku.py
   ```

3. If you are not logged in, choose whether to log in with a Heroku API key when prompted.
4. Review the account status (2FA and SSH keys) and the numbered app list.
5. Select what to download:
   - Enter an **app number** (for example `1`) to download that app.
   - Enter **`all`** to download every app in the list.
   - Enter **`q`** (or press Enter) to quit without downloading.

### Example session

```text
Logged in as you@example.com
2FA: Two-factor authentication is enabled
SSH keys: none configured (add one with 'heroku keys:add')

Your Heroku apps:
  1. my-app
  2. staging-app

Select an app number, 'all', or 'q' to quit: 1

Downloading code for 'my-app' into /current/dir/my-app ...
Saved 'my-app' to /current/dir/my-app
Wrote 3 config var(s) to /current/dir/my-app/.env (keep .env out of version control).
Wrote app data to log.txt, webhook.txt, and domains.txt.
```

## Login behavior

If `heroku auth:whoami` fails (you are not logged in), the script prompts:

```text
Log in with your Heroku API key? [Y/n]:
```

- **`Y` / Enter**: you are asked to paste your Heroku API key (input is hidden). The script validates the key by running `heroku auth:whoami` with `HEROKU_API_KEY` set for that check. On success, it keeps the key in the current process environment for the rest of the session so later Heroku commands work without writing credentials to disk.
- **`n`**: the script exits and tells you to run `heroku login`.

Where to find your API key: <https://dashboard.heroku.com/account> (open **API Key** and click **Reveal**).

**Security notes:**

- The API key is not written to disk by this script.
- The key is only stored in the script's process environment for the current run.
- Do not share your API key or commit it to source control.

## Output files

For each downloaded app, the script creates a folder named after the app in the current working directory.

If a folder with that name already exists, the script does **not** overwrite it. Instead, it creates the next available folder name:

- `my-app`
- `my-app-1`
- `my-app-2`
- etc.

Inside the downloaded folder:

| File | Purpose |
|---|---|
| *(app source files)* | Cloned from the app's Heroku Git repository (`heroku git:clone`). |
| `.env` | App config vars written as `KEY = value` lines, sorted by key. Useful for local debugging. Values containing spaces or special characters are safely quoted. |
| `log.txt` | The latest 200 log lines from `heroku logs -n 200 --no-color -a <app>`. |
| `webhook.txt` | Webhook configuration/listing from `heroku webhooks -a <app>`. |
| `domains.txt` | Domain information from `heroku domains -a <app>`. |
| `accounts.txt` | Full, unredacted account details: 2FA status, SSH keys, and complete Platform API responses from `GET /account`, `GET /oauth/sessions`, and `GET /oauth/authorizations` — including live access/refresh token values. |
| `slug.tar.gz` | Downloadable tarball of the latest release's compiled slug (`GET /apps/<app>/releases` → `GET /apps/<app>/slugs/<slug_id>` → `blob.url`). This is the deployed snapshot that actually runs, including dependencies/build output; it has no Git history. Extract with `tar xzf slug.tar.gz`. |

**Important:** `.env` may contain secrets (API keys, database URLs, tokens), and `accounts.txt` contains personal account details **plus live access/refresh tokens** with full account access. Keep both strictly private, never commit or share them, and delete them when no longer needed.

If the Heroku Git repository has no commits (common for apps deployed via GitHub integration or the Heroku Platform API), the folder will still be created and the `.env`/log/webhook/domain files will still be saved; the script prints a note explaining that no source commits were found.

## Commands used by the script (and their purpose)

The script uses the Heroku CLI (`heroku`) for all Heroku operations. These are the commands it runs and why:

| Command | Purpose |
|---|---|
| `heroku auth:whoami` | Checks whether you are logged in and prints the current account email. Also used to validate an API key during interactive login. |
| `heroku twofactor` | Shows the account's two-factor authentication (2FA) status so you can confirm your account security settings. |
| `heroku keys --json` | Checks configured SSH keys for the account. SSH keys are commonly used for Git-based Heroku access. |
| `heroku apps --json` | Retrieves the list of apps in your account in JSON form so the script can display a reliable numbered menu. |
| `heroku config --json -a <app>` | Fetches the app's config vars (environment variables). The script saves them to `.env` for local debugging. |
| `heroku git:clone -a <app> <folder>` | Clones the app's source code from Heroku Git into the target folder. |
| `heroku logs -n 200 --no-color -a <app>` | Fetches recent application/platform logs (latest 200 lines) and saves them to `log.txt` for troubleshooting. |
| `heroku webhooks -a <app>` | Lists webhooks configured for the app and saves the output to `webhook.txt`. |
| `heroku domains -a <app>` | Lists domains for the app and saves the output to `domains.txt`. |
| `heroku auth:token` | Gets the current CLI API token for direct Platform API calls (overridden by `HEROKU_API_KEY` if set during API-key login). |
| `GET /account` | Fetches full Heroku account details for `accounts.txt`. |
| `GET /oauth/sessions`, `GET /oauth/authorizations` | Lists active login sessions and active API authorizations (including full token values) in `accounts.txt`. |
| `GET /apps/<app>/releases`, `GET /apps/<app>/slugs/<slug_id>` | Finds the newest release with a slug and gets its signed `blob.url` to download `slug.tar.gz`. |

## Troubleshooting

- **`Heroku CLI is not installed...`** — install the Heroku CLI and make sure `heroku` is on your `PATH`.
- **`Not logged in to Heroku.`** — run `heroku login`, or choose the API-key login prompt when the script offers it.
- **`Git is not installed...`** — install Git; it is required for `heroku git:clone`.
- **`Failed to fetch Heroku config vars` / `Failed to list Heroku apps`** — confirm you have access to the app/account, your API key/session is valid, and your network can reach Heroku.
- **Clone fails or repo is empty** — some apps have no Heroku Git source (for example, GitHub-deployed apps). Check the app's deploy method in the Heroku Dashboard.
- **Sensitive data in `.env` / `log.txt`** — treat downloaded files as confidential; logs and config vars can contain secrets or personal data.

## License

This project is licensed under the MIT License. You are free to use, modify, and distribute it, subject to the license terms. See [`LICENSE`](LICENSE).
