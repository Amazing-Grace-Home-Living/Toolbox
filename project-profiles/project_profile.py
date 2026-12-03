"""Validate and compare small, public-safe project handoff profiles offline."""

import argparse
import json
import re
import sys
from pathlib import Path


FIELDS = ("name", "type", "repository", "branch", "domain", "registrar", "dns", "hosting")
TYPES = {"portfolio", "nonprofit", "business", "learning", "other"}
REPO = re.compile(r"(?:https://github\.com/)?([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})/?")
BRANCH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]{0,99}")
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()&+-]{0,79}")
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
MAX_BYTES = 16_384


class ProfileError(ValueError):
    """Invalid input; messages intentionally omit user-supplied values."""


def unique_object(pairs):
    obj = {}
    for field, value in pairs:
        if field in obj:
            raise ProfileError("Profile contains a duplicate field.")
        obj[field] = value
    return obj


def normalize_profile(raw):
    if not isinstance(raw, dict):
        raise ProfileError("Profile must be a JSON object.")
    if set(raw).difference(FIELDS):
        raise ProfileError("Profile contains unsupported fields. Use the example schema only.")
    for required in FIELDS[:4]:
        if required not in raw:
            raise ProfileError(f"Missing required field: {required}.")
    for field, value in raw.items():
        if not isinstance(value, str):
            raise ProfileError(f"Field must be text: {field}.")
        if value != value.strip():
            raise ProfileError(f"Remove surrounding whitespace from: {field}.")

    name = raw["name"]
    kind = raw["type"]
    if not LABEL.fullmatch(name):
        raise ProfileError("Use a short plain-text project name.")
    if kind not in TYPES:
        raise ProfileError("Use one of the project types listed in the guide.")

    repo = REPO.fullmatch(raw["repository"])
    if not repo or repo[2] in {".", ".."} or repo[2].endswith(".git"):
        raise ProfileError("Use owner/repository or a plain HTTPS GitHub repository URL.")

    branch = raw["branch"]
    if (not BRANCH.fullmatch(branch) or ".." in branch or "//" in branch
            or branch.endswith(("/", ".")) or branch.startswith("refs/")
            or any(part.startswith(".") or part.endswith(".lock") for part in branch.split("/"))):
        raise ProfileError("Use a plain branch name such as main or feature/website.")

    result = {"name": name, "type": kind, "repository": f"https://github.com/{repo[1]}/{repo[2]}", "branch": branch}
    if "domain" in raw:
        domain = raw["domain"].lower()
        labels = domain.split(".")
        if (len(domain) > 253 or len(labels) < 2
                or not re.fullmatch(r"[a-z]{2,63}|xn--[a-z0-9-]{2,59}", labels[-1])
                or any(not DNS_LABEL.fullmatch(label) for label in labels)
                or labels[-1] in {"local", "localhost", "internal", "lan", "home"}):
            raise ProfileError("Use a public-style domain name without a protocol, port, or path.")
        result["domain"] = domain

    for field in FIELDS[5:]:
        if field in raw:
            if not LABEL.fullmatch(raw[field]):
                raise ProfileError(f"Use a short provider label for: {field}.")
            result[field] = raw[field]
    return result


def read_profile(path):
    with Path(path).open("rb") as handle:
        payload = handle.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ProfileError("Profile exceeds the 16 KB input limit.")
    try:
        raw = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError) as error:
        if isinstance(error, ProfileError):
            raise
        raise ProfileError("Profile must contain valid UTF-8 JSON.") from None
    return normalize_profile(raw)


def compare_profiles(before, after):
    return [
        {"field": field, "before": before.get(field), "after": after.get(field)}
        for field in FIELDS
        if before.get(field) != after.get(field)
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "preview"):
        command = actions.add_parser(action)
        command.add_argument("profile")
    compare = actions.add_parser("compare")
    compare.add_argument("before")
    compare.add_argument("after")
    args = parser.parse_args(argv)
    try:
        if args.action == "compare":
            result = {"changes": compare_profiles(read_profile(args.before), read_profile(args.after))}
        else:
            profile = read_profile(args.profile)
            if args.action == "validate":
                print("Valid project profile.")
                return 0
            result = profile
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ProfileError) as error:
        message = str(error) if isinstance(error, ProfileError) else "Could not read the profile file."
        print(f"Error: {message}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
