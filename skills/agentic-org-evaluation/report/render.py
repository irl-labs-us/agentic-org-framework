"""Render a reviewed assessment to a standalone HTML file or Markdown, offline."""

import argparse
import base64
import json
import os
import re
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATES = {"blocked": "Fix this first", "undetermined": "What to find out",
          "supported": "What to keep"}
KINDS = {"repair": "Fix", "investigate": "Check", "preserve": "Keep"}
SECTIONS = {
    "steps": ("title detail", "ref"),
    "sides": ("title detail", ""),
    "decisions": ("title detail", ""),
    "priorities": ("id kind title action owner impact confidence evidence", "example prompt"),
    "checks": ("title detail", ""),
    "sources": ("id title detail", ""),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(item, required, optional="", lists=()):
    require(isinstance(item, dict), "Expected a JSON object")
    keys = set(required.split())
    require(keys <= item.keys(), f"Missing fields: {sorted(keys - item.keys())}")
    unknown = item.keys() - keys - set(optional.split()) - set(lists)
    require(not unknown, f"Unexpected fields: {sorted(unknown)}")
    for key in item.keys() - set(lists):
        value = item[key]
        require(isinstance(value, str) and value.strip(), f"Expected text for {key}")
        require("\n" not in value and "\r" not in value, f"Use one paragraph for {key}")


def validate(data):
    fields(data, "title byline question state verdict lead next journey comparison "
           "situation consequence preserve limits followup", lists=SECTIONS)
    state = data["state"]
    require(state in STATES, "Use supported, blocked or undetermined")
    ids = set()
    for name, (required, optional) in SECTIONS.items():
        rows = data.get(name)
        require(isinstance(rows, list) and (rows or name == "priorities"), f"Check {name}")
        for item in rows:
            fields(item, required, optional, ("evidence",) if name == "priorities" else ())
            if "id" in item:
                key = item["id"]
                require(re.fullmatch(r"[A-Za-z0-9-]{1,16}", key) and key not in ids,
                        "Use distinct short IDs")
                ids.add(key)
    require(len(data["sides"]) == 2, "Compare exactly two sides")
    sources = {item["id"] for item in data["sources"]}
    kinds = set()
    for item in data["priorities"]:
        refs = item["evidence"]
        require(isinstance(refs, list) and refs and all(isinstance(ref, str) and ref in sources
                for ref in refs), "Every priority needs valid evidence IDs")
        kind = item["kind"]
        require(kind in KINDS, "Unknown priority kind")
        kinds.add(kind)
        require(kind != "preserve" or "prompt" not in item, "No repair task for a strength")
    require(("repair" in kinds) == (state == "blocked"),
            "Only a confirmed blocker gets a repair. Use investigation for missing evidence.")
    require(state != "undetermined" or "investigate" in kinds, "Name the evidence to seek")
    require(state != "supported" or kinds <= {"preserve"}, "Preserve supported behavior")
    for step in data["steps"]:
        if "ref" in step:
            require(step["ref"] in ids - sources, "Journey refers to an unknown finding")


def stylesheet():
    css = (HERE / "style.css").read_text(encoding="utf-8")
    for font in ("archivo", "newsreader"):
        encoded = base64.b64encode((HERE / f"{font}.woff2").read_bytes()).decode("ascii")
        css = css.replace(font.upper() + "_DATA", encoded)
        css += "\n/* " + (HERE / f"{font}-license.txt").read_text(encoding="utf-8") + " */"
    return css


def print_layout(data):
    """Use plain text lengths as hints, leaving actual breaks to the browser."""
    def pairs(key):
        return sum(len(item["title"]) + len(item["detail"]) for item in data[key])

    opening = pairs("steps") + pairs("sides") + sum(
        len(data[key]) for key in ("question", "verdict", "lead", "next", "situation", "consequence")
    )
    evidence = pairs("sources") + len(data["limits"])
    # A long comparison needs a tighter map. Short source lists can share
    # a page with checks and prompts. Group longer notes when they fit.
    intro = "compact" if opening > 1700 else "open"
    notes = "brief" if evidence < 1200 else "regular" if evidence < 2400 else "dense"
    return f"{intro} {notes}"


def render(data, markdown=False):
    validate(data)
    parts = []

    def text(value):
        if markdown:
            return re.sub(r"([\\`*_{}\[\]<>#!|~])", r"\\\1", value)
        return escape(value)

    def add(html, md=""):
        if not markdown or md:
            parts.append(md if markdown else html)

    def pair(item):
        return text(item["title"]), text(item["detail"])

    def band(style, title):
        add(f'<section class="{style}"><div class="frame split"><h2>{title}</h2><div>',
            f"## {title}")

    def end():
        add("</div></div></section>")

    d = {k: text(v) for k, v in data.items() if isinstance(v, str)}
    if not markdown:
        add('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow">'
            f'<title>{d["title"]} — {d["question"]}</title><style>{stylesheet()}</style><body class="{print_layout(data)}">')
    add(f'<header class="frame"><strong>{d["title"]}</strong><small>{d["byline"]}</small></header>',
        f'{d["title"]} · {d["byline"]}')
    verdict = d["verdict"]
    if verdict.endswith("."):
        verdict = verdict[:-1] + "<i>.</i>"
    add(f'<main><section class="frame intro"><div><p class="tag">{d["state"]}</p>'
        f'<h1><em>{d["question"]}</em><span>{verdict}</span></h1>'
        f'<p class="lead">{d["lead"]}</p><p>{d["next"]}</p></div>',
        f'# {d["question"]} {d["verdict"]}\n\n**{d["state"]}**\n\n{d["lead"]}\n\n{d["next"]}')
    add(f'<div class="map"><h2>{d["journey"]}</h2><ol>', f'## {d["journey"]}')
    for n, step in enumerate(data["steps"], 1):
        title, detail = pair(step)
        ref = text(step.get("ref", ""))
        body = f'<span class="flag"><b>{ref}</b> {detail}</span>' if ref else detail
        add(f"<li><strong>{title}</strong> {body}</li>", f"{n}. **{title}** {ref + ' · ' if ref else ''}{detail}")
    add('</ol></div></section>')
    add(f'<section class="dark"><div class="frame"><h2>{d["comparison"]}</h2>'
        f'<p class="lead">{d["situation"]}</p><dl class="pair">',
        f'## {d["comparison"]}\n\n{d["situation"]}')
    for side in data["sides"]:
        title, detail = pair(side)
        add(f"<div><dt>{title}</dt><dd>{detail}</dd></div>", f"**{title}** — {detail}")
    add(f'</dl><p class="lead">{d["consequence"]}</p></div></section>', d["consequence"])
    band("coral", "Your call")
    for decision in data["decisions"]:
        title, detail = pair(decision)
        add(f'<div class="decision"><h3>{title}</h3><p>{detail}</p></div>',
            f"### {title}\n\n{detail}")
    end()
    band("priority", STATES[d["state"]])
    for item in data["priorities"]:
        key, title, action = (text(item[k]) for k in ("id", "title", "action"))
        owner = text(item["owner"])
        label = KINDS[item["kind"]]
        refs = ", ".join(item["evidence"])
        add(f'<div class="row"><span class="number">{key}</span><div><h3>{title}</h3>'
            f'<p>{action}</p><p><small>{label} · {owner} · {refs}</small></p>',
            f"### {key} · {title}\n\n{action}\n\n{label} · {owner} · {refs}")
        if "example" in item:
            example = text(item["example"])
            add(f'<aside><b>For example</b><p>{example}</p></aside>', f"**For example** — {example}")
        add("</div></div>")
    add(f'<p class="lead">{d["preserve"]}</p>', d["preserve"])
    end()
    band("sage", "How to check")
    for n, check in enumerate(data["checks"], 1):
        title, detail = pair(check)
        add(f'<div class="row"><span class="number">{n:02}</span>'
            f'<div><h3>{title}</h3><p>{detail}</p></div></div>', f"{n}. **{title}** {detail}")
    end()
    prompts = [p for p in data["priorities"] if "prompt" in p]
    layout = "details" if prompts else ""
    add(f'<section class="evidence"><div class="frame {layout}"><div><h2>What I checked</h2>', "## What I checked")
    for source in data["sources"]:
        title, detail = pair(source)
        label = text(source["id"]) + " · " + title
        add(f'<div class="source"><b>{label}</b><p>{detail}</p></div>', f"**{label}** — {detail}")
    for item in data["priorities"]:
        note = f'{item["id"]} · Impact — {text(item["impact"])} Confidence — {text(item["confidence"])}'
        add(f'<p><small>{note}</small></p>', note)
    add(f'<p>{d["limits"]}</p></div><div>', d["limits"])
    for item in prompts:
        label = "Investigate" if item["kind"] == "investigate" else "Check and repair"
        title = f'{label} {item["id"]} with your agent'
        task = text(item["prompt"])
        add(f'<div class="prompt"><h3>{title}</h3><blockquote>{task}</blockquote></div>',
            f"### {title}\n\n> {task}")
    end()
    add(f'</main><footer class="frame">{d["followup"]}</footer></body></html>', d["followup"])
    return "\n\n".join(parts) + "\n"


def write_private(path, content):
    stream = open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600))
    try:
        with stream:
            stream.write(content)
    except OSError:
        path.unlink(missing_ok=True)
        raise


def render_pair(data, folder):
    """Validate before creating anything. Never reuse a previous delivery."""
    files = {folder / f"report.{ext}": render(data, ext == "md").encode("utf-8")
             for ext in ("html", "md")}
    folder.mkdir(mode=0o700)
    created = []
    try:
        for path, content in files.items():
            write_private(path, content)
            created.append(path)
            require(path.read_bytes() == content, f"Could not verify {path}")
    except (OSError, ValueError):
        for path in created:
            path.unlink(missing_ok=True)
        folder.rmdir()
        raise
    return created


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Reviewed JSON file or - for UTF-8 JSON on standard input")
    parser.add_argument("output", type=Path, help="Unused .html or .md file, or new directory with --both")
    parser.add_argument("--both", action="store_true", help="Write and verify report.html and report.md together")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()
        data = json.loads(raw.decode("utf-8-sig"))
        if args.both:
            paths = render_pair(data, args.output)
            for path in paths:
                print(path)
        else:
            require(args.output.suffix in {".html", ".md"}, "Choose .html or .md")
            write_private(args.output, render(data, args.output.suffix == ".md").encode("utf-8"))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
