"""Create an account. Example: uv run python -m aibi.create_user alisha --role admin"""
import argparse
import getpass

from aibi.repo import user_repo


def main():
    parser = argparse.ArgumentParser(description="Create an AIBI user account")
    parser.add_argument("username")
    parser.add_argument("--role", choices=user_repo.ROLES, default="admin")
    parser.add_argument("--region", help="required for viewers")
    args = parser.parse_args()
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match")
    try:
        user_repo.create(args.username, password, args.role, args.region)
    except ValueError as error:
        raise SystemExit(f"Error: {error}")
    print(f"Created {args.role} account '{args.username.strip().lower()}'")


if __name__ == "__main__":
    main()
