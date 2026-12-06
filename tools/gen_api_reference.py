"""Regenerate docs/api-reference.md from the source.

    python tools/gen_api_reference.py

Imports every module (the built-in add-on through the add-on loader, with the simulator so nothing needs
hardware) and lists each public class, function and method with its signature and the first paragraph of its
docstring. Long or machine-specific default values (objects, absolute paths) are shortened, so the file doesn't
depend on the PC it was generated on. Anchors follow GitHub's rule (lower case, punctuation dropped).
"""
from __future__ import annotations

import importlib
import inspect
import os
import pkgutil
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SKIP = (".tests", ".fpga.", "vescentcomb.sim", "vescentcomb_addons.comb_lock.fpga")   # vendor FPGA code: as shipped


def anchor(title: str) -> str:
    return re.sub(r"[^a-z0-9 _-]", "", title.lower()).replace(" ", "-")


def _default(v) -> str:
    r = repr(v)
    if len(r) > 40 or r.startswith("<") or "Path(" in r or "/home" in r or ":\\" in r:
        return "…"
    return r


def clean_sig(obj) -> str:
    """Signature with short defaults: long, object or path defaults become … (nothing machine-specific)."""
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return "(…)"
    parts = []
    for p in sig.parameters.values():
        t = p.name
        if p.kind is p.VAR_POSITIONAL:
            t = "*" + t
        elif p.kind is p.VAR_KEYWORD:
            t = "**" + t
        if p.default is not p.empty:
            t += "=" + ("…" if type(p.default).__name__ == "_HAS_DEFAULT_FACTORY_CLASS" else _default(p.default))
        parts.append(t)
    return "(" + ", ".join(parts) + ")"


def first_para(obj) -> str:
    """The object's OWN docstring, first paragraph — not one inherited from Qt / object, nor a dataclass's
    auto-generated 'Name(field: type = …)' line."""
    d = obj.__doc__ if inspect.isclass(obj) else inspect.getdoc(obj)
    d = inspect.cleandoc(d or "")
    name = getattr(obj, "__name__", "")
    if not d or (inspect.isclass(obj) and d.startswith(name + "(")):
        return ""
    if inspect.isclass(obj) and any(d == inspect.cleandoc(getattr(b, "__doc__", None) or "") for b in obj.__mro__[1:]):
        return ""
    return d.strip().split("\n\n")[0].replace("\n", " ")


def public(mod, name, obj) -> bool:
    return not name.startswith("_") and getattr(obj, "__module__", None) == mod.__name__


def modules():
    import vescentcomb
    from vescentcomb import addonkit, sim
    from vescentcomb.settings import Settings
    import tempfile
    s = Settings(os.path.join(tempfile.gettempdir(), "api_ref_settings.json"), autosave=False)   # outside the project
    s.set("addons.dirs", [])
    addonkit.load_enabled(s, include_all=True, auto_install=False)
    sim.install(speed=60)
    names = [m.name for m in pkgutil.walk_packages(vescentcomb.__path__, "vescentcomb.")]
    import vescentcomb_addons
    names += [m.name for m in pkgutil.walk_packages(vescentcomb_addons.__path__, "vescentcomb_addons.")]
    for n in sorted(set(names)):
        if any(k in n + "." for k in SKIP) or ".addons." in n or n.endswith("__main__"):
            continue                                    # (importing a __main__ would start the app)
        try:
            yield n, importlib.import_module(n)
        except Exception as e:                                  # keep going; note it in the output
            yield n, e


def main():
    out = ["# API reference — `vescentcomb`", "",
           "Generated from the source by `tools/gen_api_reference.py`: each public class, function and method with "
           "its signature and the first paragraph of its docstring. Built-in add-ons are listed under "
           "`vescentcomb_addons.<id>`, the name scripts import them by (after the add-on loader has run, e.g. via "
           "`vescentcomb.discovery.connect_all()` or `vescentcomb.addonkit.load_enabled()`). The SLICE-FPGA-II "
           "vendor code (`comb_lock/fpga/`) is not listed.", "", "## Modules", ""]
    body, mods = [], list(modules())
    for n, mod in mods:
        out.append(f"- [`{n}`](#{anchor(n)})")
    for n, mod in mods:
        body += ["", f"## `{n}`", ""]
        if isinstance(mod, Exception):
            body.append(f"*(not importable here: {type(mod).__name__})*")
            continue
        if first_para(mod):
            body += [first_para(mod), ""]
        for name, obj in sorted(vars(mod).items()):
            if inspect.isclass(obj) and public(mod, name, obj):
                body += [f"### class `{name}{clean_sig(obj)}`", ""]
                if first_para(obj):
                    body += [first_para(obj), ""]
                for mn, m in sorted(vars(obj).items()):
                    if mn.startswith("_") or not (inspect.isfunction(m) or isinstance(m, (staticmethod, classmethod, property))):
                        continue
                    f = m.fget if isinstance(m, property) else getattr(m, "__func__", m)
                    sig = "" if isinstance(m, property) else clean_sig(f)
                    doc = first_para(f)
                    body.append(f"- `{mn}{sig}`" + (f" — {doc}" if doc else ""))
                body.append("")
            elif inspect.isfunction(obj) and public(mod, name, obj):
                body += [f"### `{name}{clean_sig(obj)}`", ""]
                if first_para(obj):
                    body += [first_para(obj), ""]
    text = "\n".join(out + body).rstrip() + "\n"
    text = text.replace(ROOT.replace("\\", "/"), "…").replace(ROOT, "…")
    with open(os.path.join(ROOT, "docs", "api-reference.md"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"docs/api-reference.md: {len(mods)} modules, {len(text.splitlines())} lines")


if __name__ == "__main__":
    main()
