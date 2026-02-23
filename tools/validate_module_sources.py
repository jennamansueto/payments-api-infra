#!/usr/bin/env python3
"""Validate that all environment Terraform configs use the correct
networking module name, source prefix, semver ref, and that the
module-lock.json file agrees with the declared ref."""

import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ENVS_DIR = REPO_ROOT / "envs"

REQUIRED_MODULE_NAME = "networking"
REQUIRED_REPO_NAME = "tf-mod-networking"
SOURCE_RE = re.compile(r"tf-mod-networking/versions/(v\d+)$")
VERSION_REGEX = re.compile(r"^v\d+$")

# Regex to extract module blocks: module "<name>" { ... source = "..." ... }
MODULE_BLOCK_RE = re.compile(
    r'module\s+"([^"]+)"\s*\{[^}]*?source\s*=\s*"([^"]*)"',
    re.DOTALL,
)


def parse_version_from_source(source: str) -> str | None:
    """Extract the version directory (e.g. v1, v2) from a relative path source."""
    match = SOURCE_RE.search(source)
    if match:
        return match.group(1)
    return None


def validate_env(env_path: Path) -> list[str]:
    """Return a list of error strings for a single environment directory."""
    errors: list[str] = []
    main_tf = env_path / "main.tf"
    lock_file = env_path / "module-lock.json"

    if not main_tf.exists():
        errors.append(f"{env_path.name}: main.tf not found")
        return errors

    tf_content = main_tf.read_text()
    modules = MODULE_BLOCK_RE.findall(tf_content)

    if not modules:
        errors.append(f"{env_path.name}: no module blocks found in main.tf")
        return errors

    # Check each module block
    for mod_name, mod_source in modules:
        # Module name must be exactly "networking"
        if mod_name != REQUIRED_MODULE_NAME:
            errors.append(
                f"{env_path.name}: module name must be '{REQUIRED_MODULE_NAME}', "
                f"got '{mod_name}'"
            )
            continue

        # Source must contain tf-mod-networking/versions/vN
        if REQUIRED_REPO_NAME not in mod_source:
            errors.append(
                f"{env_path.name}: module source must reference repo "
                f"'{REQUIRED_REPO_NAME}', got '{mod_source}'"
            )

        # Version directory must match pattern vN
        version = parse_version_from_source(mod_source)
        if version is None:
            errors.append(
                f"{env_path.name}: module source must end with "
                f"'tf-mod-networking/versions/vN', got '{mod_source}'"
            )
        elif not VERSION_REGEX.match(version):
            errors.append(
                f"{env_path.name}: module version '{version}' does not match "
                f"pattern {VERSION_REGEX.pattern}"
            )

        # Validate module-lock.json consistency
        if not lock_file.exists():
            errors.append(f"{env_path.name}: module-lock.json not found")
        else:
            try:
                lock_data = json.loads(lock_file.read_text())
                lock_modules = lock_data.get("modules", {})
                if REQUIRED_MODULE_NAME not in lock_modules:
                    errors.append(
                        f"{env_path.name}: module-lock.json missing "
                        f"'{REQUIRED_MODULE_NAME}' entry"
                    )
                else:
                    lock_entry = lock_modules[REQUIRED_MODULE_NAME]
                    lock_version = lock_entry.get("version", "")
                    if version and lock_version != version:
                        errors.append(
                            f"{env_path.name}: module-lock.json version '{lock_version}' "
                            f"does not match main.tf version '{version}'"
                        )
                    lock_source = lock_entry.get("source", "")
                    if lock_source != REQUIRED_REPO_NAME:
                        errors.append(
                            f"{env_path.name}: module-lock.json source "
                            f"'{lock_source}' does not match expected "
                            f"'{REQUIRED_REPO_NAME}'"
                        )
            except json.JSONDecodeError as exc:
                errors.append(
                    f"{env_path.name}: module-lock.json is not valid JSON: {exc}"
                )

    return errors


def main() -> None:
    if not ENVS_DIR.is_dir():
        print(f"ERROR: envs directory not found at {ENVS_DIR}", file=sys.stderr)
        sys.exit(1)

    env_dirs = sorted(p for p in ENVS_DIR.iterdir() if p.is_dir())
    if not env_dirs:
        print("ERROR: no environment directories found under envs/", file=sys.stderr)
        sys.exit(1)

    all_errors: list[str] = []
    for env_dir in env_dirs:
        print(f"  Checking {env_dir.name} ...")
        errs = validate_env(env_dir)
        all_errors.extend(errs)

    if all_errors:
        print("\nValidation FAILED:", file=sys.stderr)
        for err in all_errors:
            print(f"  ✗ {err}", file=sys.stderr)
        sys.exit(1)
    else:
        print("\nAll module sources validated successfully.")


if __name__ == "__main__":
    main()
