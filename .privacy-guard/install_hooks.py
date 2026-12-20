# Copyright (c) 2026 CareOps contributors.
# SPDX-License-Identifier: Apache-2.0
"""Install a frozen reviewed guard into this independent clone's real hooks."""

import fcntl
import hashlib
import json
import os
import shlex
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

FILES = (
    "pre_push.py",
    "presidio_scan.py",
    "presidio-policy.json",
    "presidio-reviewed-findings.json",
    "document-approvals.json",
)


def atomic(path, data, *, exclusive=False, mode=0o700):
    fd, name = tempfile.mkstemp(prefix=".privacy-install-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, mode)
        if exclusive:
            os.link(name, path)
        else:
            os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def retained_hooks(bundle, hooks, before, prior):
    """Preserve the predecessor directory and its existing framework legacy hook."""
    paths, hashes, additions = {}, {}, {}
    recorded = prior.get("retainedHookHashes") if prior is not None else None
    if (
        prior is not None
        and "retainedHookHashes" in prior
        and (not isinstance(recorded, dict) or set(recorded) != set(before))
    ):
        raise ValueError("retained_owner")
    for event, data in before.items():
        saved = bundle / (event + ".legacy")
        retained = hooks / (event + ".privacy-previous")
        for path in (saved, retained):
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError("linked_retained_hook")
        if prior is not None:
            present = prior["previousHookPresence"][event]
            if not isinstance(present, bool) or saved.exists() != present:
                raise ValueError("changed_retained_owner")
            data = saved.read_bytes() if present else None
        elif saved.exists():
            raise ValueError("unowned_retained_backup")
        if data is None:
            if retained.exists() or (
                recorded is not None and recorded[event] is not None
            ):
                raise ValueError("unexpected_retained_hook")
            paths[event], hashes[event] = None, None
            continue
        owner = saved if prior is not None else hooks / event
        if not os.access(owner, os.X_OK):
            raise ValueError("non_executable_legacy")
        digest = hashlib.sha256(data).hexdigest()
        if recorded is not None:
            if (
                recorded[event] != digest
                or not retained.is_file()
                or not os.access(retained, os.X_OK)
                or retained.read_bytes() != data
            ):
                raise ValueError("changed_retained_owner")
        else:
            if retained.exists():
                raise ValueError("unowned_retained_hook")
            if prior is None:
                additions[saved] = data
            additions[retained] = data
        paths[event], hashes[event] = retained, digest
    return paths, hashes, additions


def main():
    root = Path(
        subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True
        ).strip()
    ).resolve()
    common = Path(
        subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            text=True,
        ).strip()
    ).resolve()
    if (
        sys.version_info[:3] != (3, 15, 1)
        or Path(sys.prefix).resolve() != root / ".venv-privacy-hooks"
    ):
        raise ValueError("runtime")
    configured = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
        check=False,
    )
    if configured.returncode not in {0, 1} or configured.stdout.strip() not in {
        "",
        str(common / "hooks"),
    }:
        raise ValueError("existing_configuration_requires_qualified_chain")
    bundle, hooks = common / "privacy-hooks-v1", common / "hooks"
    if any(
        p.is_symlink()
        for p in [bundle, hooks, bundle / "installation.json", bundle / "install.lock"]
    ):
        raise ValueError("linked_owner")
    bundle.mkdir(mode=0o700, exist_ok=True)
    hooks.mkdir(exist_ok=True)
    with (bundle / "install.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt_file = bundle / "installation.json"
        prior_bytes = receipt_file.read_bytes() if receipt_file.exists() else None
        prior_mode = (
            stat.S_IMODE(receipt_file.stat().st_mode) if receipt_file.exists() else None
        )
        prior = json.loads(prior_bytes) if prior_bytes is not None else None
        events = ("pre-commit", "pre-push")
        if any((hooks / event).is_symlink() for event in events):
            raise ValueError("linked_hook")
        before = {
            event: (hooks / event).read_bytes() if (hooks / event).exists() else None
            for event in events
        }
        before_modes = {
            event: stat.S_IMODE((hooks / event).stat().st_mode)
            if before[event] is not None
            else None
            for event in events
        }
        if prior is not None:
            for event, data in before.items():
                if (
                    data is None
                    or hashlib.sha256(data).hexdigest()
                    != prior["installedHookHashes"][event]
                ):
                    raise ValueError("changed_owner")
        retained, retained_hashes, additions = retained_hooks(
            bundle, hooks, before, prior
        )
        payload = {
            name: (root / ".privacy-guard" / name).read_bytes() for name in FILES
        }
        if any((root / ".privacy-guard" / name).is_symlink() for name in FILES):
            raise ValueError("linked_source")
        identity = hashlib.sha256(
            b"".join(name.encode() + b"\0" + data for name, data in payload.items())
        ).hexdigest()
        snapshots = bundle / "snapshots"
        snapshots.mkdir(mode=0o700, exist_ok=True)
        target = snapshots / identity
        if target.is_symlink():
            raise ValueError("snapshot")
        target.mkdir(mode=0o700, exist_ok=True)
        for name, data in payload.items():
            path = target / name
            if path.is_symlink() or (path.exists() and path.read_bytes() != data):
                raise ValueError("snapshot")
            if not path.exists():
                path.write_bytes(data)
        header = "#!/bin/sh\nset -eu\ncheckout_root=$(git rev-parse --show-toplevel)\n"
        driver = '"$checkout_root/.venv-privacy-hooks/bin/python" -I ' + shlex.quote(
            str(target / "pre_push.py")
        )
        legacy_push = retained["pre-push"]
        if legacy_push is not None:
            driver += " --legacy " + shlex.quote(str(legacy_push))
        push = (
            header
            + "if CAREOPS_NOTIFICATION_WRAPPED=1 "
            + driver
            + ' "$@" >/dev/null 2>&1; then\n echo "Repository privacy guards passed."\n exit 0\nfi\necho "Push blocked; diagnostic content withheld." >&2\nif [ -z "${CI:-}" ] && [ "$(uname -s)" = Darwin ]; then\n osascript -e \'display notification "Push blocked. Review the local privacy gate." with title "Repository privacy"\' >/dev/null 2>&1 || true\nfi\nexit 1\n'
        )
        legacy_commit = retained["pre-commit"]
        commit = header
        if legacy_commit is not None:
            commit += (
                "if ! "
                + shlex.quote(str(legacy_commit))
                + ' "$@" >/dev/null 2>&1; then echo "Commit blocked by retained guard; diagnostics withheld." >&2; exit 1; fi\n'
            )
        commit += 'cd "$checkout_root"\nif [ "$(gitleaks version 2>/dev/null)" != "8.30.1" ]; then echo "Commit blocked: required secret scanner unavailable." >&2; exit 1; fi\nif ! git diff --cached --check >/dev/null 2>&1 || ! gitleaks git . --pre-commit --staged --gitleaks-ignore-path /dev/null --ignore-gitleaks-allow --redact --no-banner >/dev/null 2>&1; then echo "Commit blocked; diagnostics withheld." >&2; exit 1; fi\n'
        texts = {"pre-push": push.encode(), "pre-commit": commit.encode()}
        receipt = {
            "sourceFingerprint": identity,
            "snapshot": str(target),
            "installedHookHashes": {
                k: hashlib.sha256(v).hexdigest() for k, v in texts.items()
            },
            "previousHookPresence": {k: retained[k] is not None for k in before},
            "retainedHookHashes": retained_hashes,
            "root": str(root),
            "originalConfigurationPreserved": True,
        }
        receipt_data = (json.dumps(receipt, indent=2) + "\n").encode()
        replaced, created = [], []
        try:
            for path, data in additions.items():
                atomic(path, data, exclusive=True)
                created.append((path, data))
            for event, retained_path in retained.items():
                if retained_path is not None:
                    for path in (bundle / (event + ".legacy"), retained_path):
                        if (
                            path.is_symlink()
                            or not path.is_file()
                            or not os.access(path, os.X_OK)
                            or hashlib.sha256(path.read_bytes()).hexdigest()
                            != retained_hashes[event]
                        ):
                            raise ValueError("retained_readback")
            for event, data in texts.items():
                path = hooks / event
                current = path.read_bytes() if path.exists() else None
                if path.is_symlink() or current != before[event]:
                    raise ValueError("concurrent_change")
                atomic(path, data)
                replaced.append((path, before[event], before_modes[event], data))
                if path.is_symlink() or path.read_bytes() != data:
                    raise ValueError("readback")
            current = receipt_file.read_bytes() if receipt_file.exists() else None
            if receipt_file.is_symlink() or current != prior_bytes:
                raise ValueError("concurrent_receipt_change")
            atomic(receipt_file, receipt_data)
            replaced.append((receipt_file, prior_bytes, prior_mode, receipt_data))
            if receipt_file.is_symlink() or receipt_file.read_bytes() != receipt_data:
                raise ValueError("receipt_readback")
        except Exception:
            for path, previous, mode, data in reversed(replaced):
                if (
                    not path.is_symlink()
                    and path.is_file()
                    and path.read_bytes() == data
                ):
                    if previous is None:
                        path.unlink()
                    else:
                        atomic(path, previous, mode=mode)
            for path, data in reversed(created):
                if (
                    not path.is_symlink()
                    and path.is_file()
                    and path.read_bytes() == data
                ):
                    path.unlink()
            raise
    print(
        "Installed hooks read back; existing chain retained; missing scanner blocks pushes."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- fail closed without exposing paths or source
        print(
            "Hook installation refused; diagnostic content withheld.", file=sys.stderr
        )
        raise SystemExit(1)
