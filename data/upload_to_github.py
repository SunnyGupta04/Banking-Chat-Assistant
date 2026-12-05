# upload_to_github.py
# Uploads this project to GitHub safely. It never uploads the .env file.

import subprocess

REPO_URL = "https://github.com/SunnyGupta04/Banking-Chat-Assistant.git"
BRANCH = "main"
COMMIT_MESSAGE = "Banking chat assistant"


def run(args):
    """Run a git command and return (success, output)."""
    result = subprocess.run(["git"] + args, capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output


def step(title):
    print(f"\n--- {title} ---")


def ensure_gitignore():
    """Make sure .env is listed in .gitignore."""
    try:
        with open(".gitignore", "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f]
    except FileNotFoundError:
        lines = []
    if ".env" not in lines:
        with open(".gitignore", "a", encoding="utf-8") as f:
            f.write("\n.env\n")
        print("Added .env to .gitignore")
    else:
        print(".env is already in .gitignore")


def main():
    step("1. Checking Git")
    ok, out = run(["--version"])
    if not ok:
        print("Git is not installed. Install it from https://git-scm.com and try again.")
        return
    print(out)

    step("2. Preparing the folder")
    ok, _ = run(["rev-parse", "--is-inside-work-tree"])
    if not ok:
        run(["init"])
        run(["branch", "-M", BRANCH])
        print("Created a new Git repository.")
    else:
        print("Git repository found.")

    step("3. Protecting your secret key")
    ensure_gitignore()
    # If .env was uploaded before, remove it from Git (the file stays on your computer)
    run(["rm", "--cached", "--ignore-unmatch", ".env"])

    step("4. Saving your files")
    run(["add", "."])
    ok, staged = run(["diff", "--cached", "--name-only"])
    staged_files = staged.splitlines()
    if ".env" in staged_files:
        print("STOPPED: .env is still in the upload list. Nothing was pushed.")
        return
    if not staged_files:
        print("No new changes to save.")
    else:
        ok, out = run(["commit", "-m", COMMIT_MESSAGE])
        if not ok:
            print(out)
            if "Please tell me who you are" in out:
                print("\nSet your name and email first, then run this script again:")
                print('git config --global user.name "Your Name"')
                print('git config --global user.email "your-email@example.com"')
            return
        print("Files saved.")

    step("5. Connecting to GitHub")
    ok, _ = run(["remote", "get-url", "origin"])
    if ok:
        run(["remote", "set-url", "origin", REPO_URL])
        print("Updated the GitHub link.")
    else:
        run(["remote", "add", "origin", REPO_URL])
        print("Added the GitHub link.")

    step("6. Uploading to GitHub")
    ok, out = run(["push", "-u", "origin", BRANCH])
    print(out)
    if ok:
        print(f"\nDone! Check your project at {REPO_URL.replace('.git', '')}")
    else:
        print("\nThe upload did not finish. If a sign-in window appeared, sign in and run this script again.")


if __name__ == "__main__":
    main()