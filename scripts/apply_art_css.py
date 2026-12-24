#!/usr/bin/env python3
"""Add the launcher art CSS to the staged index.html: axolotl pfp in the sidebar, key art background."""
import argparse
from pathlib import Path

CSS = (
    '\n/* Axolotl Client art: real pfp in the sidebar, key art behind the launcher */\n'
    '#ax-launcher{background:linear-gradient(180deg,rgba(11,12,16,0.84),rgba(11,12,16,0.95)),'
    'url("launcher-bg.jpg") center / cover no-repeat,var(--ax-bg)}\n'
    '#ax-launcher .ax-side-logo{background:url("icon.png") center / cover no-repeat;'
    'color:transparent;font-size:0}\n'
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--web", default="site")
    args = parser.parse_args()
    index = Path(args.web) / "index.html"
    text = index.read_text(encoding="utf-8")
    if 'id="ax-art-css"' in text:
        print("art css already there")
        return
    if "</head>" not in text:
        raise SystemExit("no </head> in %s" % index)
    text = text.replace("</head>", '<style id="ax-art-css">' + CSS + "</style>\n</head>", 1)
    index.write_text(text, encoding="utf-8")
    print("art css added to %s" % index)


if __name__ == "__main__":
    main()
