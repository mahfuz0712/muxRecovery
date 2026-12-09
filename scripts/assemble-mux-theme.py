#!/usr/bin/env python3
"""Assemble the MUX landscape theme from the upstream portrait theme + our overlay.

  assemble-mux-theme.py <upstream_portrait_hdpi_dir> <out_dir> [--overlay DIR]

Why assemble instead of rewriting: the upstream theme positions almost every object with
%variables% (see docs/09). Keeping the upstream pages, actions and templates and replacing
only (a) the layout variables, (b) images/fonts/styles and (c) chosen templates keeps every
recovery function. Engine rule (pages.cpp): a template name defined twice is drawn twice, so
overrides REPLACE upstream files; they are never layered as duplicate templates. Variables
are the exception: a later <variable> overwrites an earlier one.

Steps: copy upstream -> patch variable values in place from overlay/resources/mux_vars.xml (names
not defined upstream go into resources/mux_vars_extra.xml, included first) -> set resolution
1280x800 -> copy the other overlay files over the copy.
Pure stdlib. Nothing here is hardware-tested.
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OVERLAY = os.path.join(HERE, "..", "theme", "mux_landscape", "overlay")


VAR_RE = re.compile(r'(<variable\s+name="([^"]+)"\s+value=")([^"]*)(")')


def read_table(path):
    """name -> value from overlay/resources/mux_vars.xml (plain <variable name value> lines)."""
    table = {}
    for m in VAR_RE.finditer(open(path, encoding="utf-8").read()):
        table[m.group(2)] = m.group(3)
    return table


def patch_in_place(out, table):
    """Variables are evaluated once, in file order (pages.cpp), so derived values such as
    '72+%cutout_w%' keep the OLD base value if only a later file overrides it. Patch the
    upstream definitions where they are; names defined nowhere upstream are returned."""
    found = set()
    for sub in ("resources", "themes"):
        for d, dirs, fs in os.walk(os.path.join(out, sub)):
            dirs[:] = [x for x in dirs if x not in ("sed", "styles")]
            for f in fs:
                if not f.endswith(".xml"):
                    continue
                path = os.path.join(d, f)
                txt = open(path, encoding="utf-8").read()

                def rep(m):
                    if m.group(2) in table:
                        found.add(m.group(2))
                        return m.group(1) + table[m.group(2)] + m.group(4)
                    return m.group(0)
                new = VAR_RE.sub(rep, txt)
                if new != txt:
                    open(path, "w", encoding="utf-8").write(new)
    return {k: v for k, v in table.items() if k not in found}


def assemble(upstream, out, overlay=DEFAULT_OVERLAY):
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(upstream, out)
    table = {}
    for tname in ("mux_vars_generated.xml", "mux_vars.xml"):  # manual file last: it wins
        tp = os.path.join(overlay, "resources", tname)
        if os.path.isfile(tp):
            table.update(read_table(tp))
    missing = patch_in_place(out, table)
    ui_path = os.path.join(out, "ui.xml")
    ui = open(ui_path, encoding="utf-8").read()
    ui, n = re.subn(r'<resolution\s+width="\d+"\s+height="\d+"\s*/>', '<resolution width="1280" height="800"/>', ui)
    if n != 1:
        raise SystemExit("ui.xml: resolution tag not found exactly once")
    first = re.search(r'<include>\s*', ui)
    if not first:
        raise SystemExit("ui.xml: <include> not found")
    # names with no upstream definition (engine-provided or new) are defined FIRST, in a new file
    extra = ["<?xml version=\"1.0\"?>", "<recovery>", "\t<variables>"]
    extra += [f'\t\t<variable name="{k}" value="{v}"/>' for k, v in sorted(missing.items())]
    extra += ["\t</variables>", "</recovery>", ""]
    open(os.path.join(out, "resources", "mux_vars_extra.xml"), "w", encoding="utf-8").write("\n".join(extra))
    ui = ui[:first.end()] + '<xml name="/twres/resources/mux_vars_extra.xml"/>\n\t\t' + ui[first.end():]
    open(ui_path, "w", encoding="utf-8").write(ui)
    copied = []
    if os.path.isdir(overlay):
        for d, _, fs in os.walk(overlay):
            for f in fs:
                src = os.path.join(d, f)
                rel = os.path.relpath(src, overlay)
                if rel in (os.path.join("resources", "mux_vars.xml"), os.path.join("resources", "mux_vars_generated.xml")):
                    continue  # the table is applied above, not copied
                dst = os.path.join(out, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(rel)
    print(f"variables patched in place: {len(table) - len(missing)}; defined first (no upstream definition): {sorted(missing)}")
    return sorted(copied)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("upstream")
    ap.add_argument("out")
    ap.add_argument("--overlay", default=DEFAULT_OVERLAY)
    a = ap.parse_args()
    files = assemble(a.upstream, a.out, a.overlay)
    print(f"assembled {a.out}: {len(files)} overlay files")
    for f in files:
        print("  +", f)


if __name__ == "__main__":
    main()
