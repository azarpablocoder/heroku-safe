#!/usr/bin/env python3
"""Check Heroku login, show account status, and download selected apps' data."""

import getpass
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LOG_LINES = 200


def run_heroku(*args):
    """Run a Heroku CLI command and return its CompletedProcess."""
    return subprocess.run(
        ["heroku", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def get_app_names():
    """Return the names of all apps belonging to the logged-in user."""
    result = run_heroku("apps", "--json")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Failed to list Heroku apps.")

    try:
        apps = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Could not parse Heroku app list.") from exc

    return [app["name"] for app in apps if isinstance(app, dict) and app.get("name")]


def get_config_vars(app_name):
    """Return the app's Heroku config vars as a dict."""
    result = run_heroku("config", "--json", "-a", app_name)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Failed to fetch Heroku config vars.")

    try:
        config = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Could not parse Heroku config vars.") from exc

    if not isinstance(config, dict):
        raise RuntimeError("Unexpected Heroku config vars format.")
    return config


def print_account_status():
    """Display 2FA and SSH key status below the logged-in username."""
    twofactor = run_heroku("twofactor")
    status = twofactor.stdout.strip() or twofactor.stderr.strip() or "Could not check 2FA status."
    print(f"2FA: {status}")

    keys = run_heroku("keys", "--json")
    if keys.returncode != 0:
        print(f"SSH keys: {keys.stderr.strip() or 'could not check SSH key status'}")
        return

    try:
        key_list = json.loads(keys.stdout)
    except json.JSONDecodeError:
        print(keys.stdout.strip() or "SSH keys: could not parse status")
        return

    if not isinstance(key_list, list):
        print("SSH keys: could not parse status")
        return
    if not key_list:
        print("SSH keys: none configured (add one with 'heroku keys:add')")
        return

    print(f"SSH keys: {len(key_list)} key(s) configured")
    for key in key_list:
        label = key.get("comment") or key.get("email") or key.get("fingerprint", "unknown")
        print(f"  - {label}")


def format_env_value(value):
    """Quote values containing whitespace or special characters for .env files."""
    value = str(value)
    if not value or any(char in value for char in ' \t\n\r"\'#\\$'):
        return "'" + value.replace("'", "'\"'\"'") + "'"
    return value


def write_env_file(target, config_vars):
    """Write config vars as 'key = value' lines into <target>/.env."""
    env_path = target / ".env"
    with env_path.open("w", encoding="utf-8") as env_file:
        for key, value in sorted(config_vars.items()):
            env_file.write(f"{key} = {format_env_value(value)}\n")
    return env_path


def save_app_output(target, filename, *args):
    """Run a Heroku command for an app and save its output to <target>/<filename>."""
    result = run_heroku(*args)
    path = target / filename
    path.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode != 0:
        print(
            f"Warning: '{' '.join(args)}' failed: {result.stderr.strip() or 'unknown error'}",
            file=sys.stderr,
        )
    return path


def select_apps(app_names):
    """Display a numbered menu and return the chosen app names ('all' selects every app)."""
    print("\nYour Heroku apps:")
    for number, name in enumerate(app_names, start=1):
        print(f"  {number}. {name}")

    while True:
        try:
            choice = input("\nSelect an app number, 'all', or 'q' to quit: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return []

        if not choice or choice.lower() in ("q", "quit", "exit"):
            return []

        try:
            index = int(choice)
        except ValueError:
            if choice.lower() == "all":
                return list(app_names)
            print("Please enter a valid number or 'all'.")
            continue

        if 1 <= index <= len(app_names):
            return [app_names[index - 1]]
        print(f"Please enter a number between 1 and {len(app_names)} or 'all'.")


def next_available_folder(app_name):
    """Return an unused folder path: <app>, then <app>-1, <app>-2, and so on."""
    base = Path.cwd() / app_name
    if not base.exists():
        return base

    suffix = 1
    while True:
        candidate = Path.cwd() / f"{app_name}-{suffix}"
        if not candidate.exists():
            return candidate
        suffix += 1


def download_app(app_name):
    """Create a folder named after the app, clone its code, and save config vars and app data."""
    if shutil.which("git") is None:
        print("Git is not installed; it is required to download app code.", file=sys.stderr)
        return 1

    try:
        config_vars = get_config_vars(app_name)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    target = next_available_folder(app_name)

    print(f"\nDownloading code for '{app_name}' into {target} ...")
    result = run_heroku("git:clone", "-a", app_name, str(target))
    if result.returncode != 0:
        if target.is_dir() and not any(target.iterdir()):
            target.rmdir()
        print(result.stderr.strip() or result.stdout.strip() or "Failed to download app code.", file=sys.stderr)
        return result.returncode

    repo_has_files = any(item.name != ".git" for item in target.iterdir())
    env_path = write_env_file(target, config_vars)
    log_path = save_app_output(
        target, "log.txt", "logs", "-n", str(LOG_LINES), "--no-color", "-a", app_name
    )
    webhook_path = save_app_output(target, "webhook.txt", "webhooks", "-a", app_name)
    domains_path = save_app_output(target, "domains.txt", "domains", "-a", app_name)

    print(f"Saved '{app_name}' to {target}")
    print(f"Wrote {len(config_vars)} config var(s) to {env_path} (keep .env out of version control).")
    print(f"Wrote app data to {log_path.name}, {webhook_path.name}, and {domains_path.name}.")
    if not repo_has_files:
        print("Note: this app's Heroku Git repo has no commits (it may be deployed via GitHub or the Platform API).")
    return 0


def login_with_api_key():
    """Interactively authenticate with a Heroku API key for the current session."""
    answer = input("\nLog in with your Heroku API key? [Y/n]: ").strip().lower()
    if answer not in ("", "y", "yes"):
        print("Run 'heroku login' when you're ready.")
        return 1

    print("Find your API key at https://dashboard.heroku.com/account (API Key -> Reveal).", flush=True)
    for _ in range(3):
        try:
            api_key = getpass.getpass("Heroku API key (hidden): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 1

        if not api_key:
            print("No API key entered.", file=sys.stderr)
            return 1

        env = os.environ.copy()
        env["HEROKU_API_KEY"] = api_key
        result = subprocess.run(
            ["heroku", "auth:whoami"],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            os.environ["HEROKU_API_KEY"] = api_key
            print(f"Logged in as {result.stdout.strip()} (using API key for this session).")
            return 0
        print(result.stderr.strip() or "Invalid Heroku API key. Please try again.", file=sys.stderr)

    return 1


def main():
    if shutil.which("heroku") is None:
        print(
            "Heroku CLI is not installed. "
            "Install it from https://devcenter.heroku.com/articles/heroku-cli",
            file=sys.stderr,
        )
        return 1

    whoami = run_heroku("auth:whoami")
    if whoami.returncode != 0 or not whoami.stdout.strip():
        print("Not logged in to Heroku.", file=sys.stderr)
        if login_with_api_key() != 0:
            return 1
    else:
        print(f"Logged in as {whoami.stdout.strip()}")

    print_account_status()

    try:
        app_names = get_app_names()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if not app_names:
        print("No apps found.")
        return 0

    chosen_apps = select_apps(app_names)
    if not chosen_apps:
        print("No app selected.")
        return 0

    status = 0
    for app_name in chosen_apps:
        if download_app(app_name) != 0:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
