"""Which patch this code is at — and, inside a built exe, when and from what it was built."""
from __future__ import annotations

import json
import os
import sys

PATCH = 25          # updated by every patch


def info() -> dict:
    """version / patch; in a built exe also the build date and git commit (build.json, written by the build)."""
    from . import __version__
    d = {"version": __version__, "patch": PATCH, "frozen": bool(getattr(sys, "frozen", False)),
         "built": None, "git": None}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as fh:
                b = json.load(fh)
            d.update(built=b.get("built"), git=b.get("git"), patch=b.get("patch", PATCH))
        except Exception:
            pass
    return d


def summary() -> str:
    i = info()
    s = f"version {i['version']} · patch {i['patch']}"
    if i["built"]:
        s += f" · built {i['built']}"
    if i["git"]:
        s += f" · git {i['git']}"
    return s + ("" if i["frozen"] else " · running from source")
