#!/usr/bin/env python3
"""Inject the Axolotl public proxy/store/report meta tags into an offline game.html.

The standalone offline build (game.html) does not carry the axolotl-* meta tags that
the all-in-one launcher build gets from the staged site, so the in-game Mods screen
thinks CurseForge (and the layout store / mod reports / community configs) is
unconfigured. This script copies those meta tags from site/index.html into the
<head> of the generated game.html (or any HTML file passed to it).

Operates on raw bytes so Win1252-encoded offline HTML is not corrupted (the meta
tags themselves are ASCII).
"""
import os
import re
import sys

NAMES = ("axolotl-curseforge-proxy", "axolotl-layout-store",
         "axolotl-mod-reports", "axolotl-community-configs")


def collect_meta_tags(site_index):
    try:
        with open(site_index, "rb") as f:
            doc = f.read()
    except OSError:
        return []
    tags = []
    for name in NAMES:
        pat = rb'<meta name="' + re.escape(name.encode("ascii")) + rb'" content="[^"]*"\s*/?>'
        m = re.search(pat, doc)
        if m:
            tags.append(m.group(0))
    return tags


def inject(html_path, site_index):
    with open(html_path, "rb") as f:
        doc = f.read()
    tags = collect_meta_tags(site_index)
    if not tags:
        print("[inject_axolotl_meta] no axolotl-* meta tags found in %s" % site_index)
        return 0
    to_add = [t for t in tags if t not in doc]
    if not to_add:
        print("[inject_axolotl_meta] all tags already present in %s" % html_path)
        return 0
    injection = b"\n".join(to_add) + b"\n"
    marker = b"</head>"
    if marker in doc:
        doc = doc.replace(marker, injection + marker, 1)
    else:
        marker2 = b"<head>"
        if marker2 in doc:
            doc = doc.replace(marker2, marker2 + b"\n" + injection, 1)
        else:
            doc = injection + doc
    with open(html_path, "wb") as f:
        f.write(doc)
    print("[inject_axolotl_meta] injected %d tags into %s" % (len(to_add), html_path))
    return len(to_add)


def main():
    if len(sys.argv) < 2:
        print("usage: inject_axolotl_meta.py <html-file> [site-index]", file=sys.stderr)
        return 2
    html_path = sys.argv[1]
    site_index = sys.argv[2] if len(sys.argv) > 2 else os.path.join("site", "index.html")
    if not os.path.isabs(site_index):
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cand = os.path.join(repo_root, site_index)
        if os.path.isfile(cand):
            site_index = cand
    if not os.path.isfile(html_path):
        print("[inject_axolotl_meta] html file not found: %s" % html_path, file=sys.stderr)
        return 1
    inject(html_path, site_index)
    return 0


if __name__ == "__main__":
    sys.exit(main())
