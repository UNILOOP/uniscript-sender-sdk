"""Build user-facing references from the same inputs as the conformance suite."""

import json
import re
import textwrap
from html import escape

from conformance.common import OPS, ROOT, SPEC, load, operation
from conformance.runner import CASES, FLOWS

GUIDES = load("docgen/guides.json")
EXT = {
    "ruby": "rb",
    "python": "py",
    "go": "go",
    "java": "java",
    "node": "ts",
    "php": "php",
    "dotnet": "cs",
}
NAMES = {
    "ruby": "Ruby",
    "python": "Python",
    "go": "Go",
    "java": "Java",
    "node": "Node.js",
    "php": "PHP",
    "dotnet": ".NET",
    "reference": "HTTP",
}
FEATURES = set(GUIDES) | set(OPS) | {f["id"] for f in FLOWS}


def snippets(path, lang):
    result = {}
    for source in sorted(path.rglob("*." + EXT[lang])):
        if source.is_symlink() or not source.resolve().is_relative_to(path.resolve()):
            raise ValueError("External snippet path")
        active = None
        lines = []
        description = ""
        for line_no, line in enumerate(source.read_text().splitlines(), 1):
            marker = re.fullmatch(r"\s*(?:#|//)\s*@uniscript\s+(.+?)\s*", line)
            if not marker:
                if active:
                    lines.append(line)
                continue
            tag = marker[1]
            if tag == "end":
                if not active or not any(
                    l.strip() and not l.lstrip().startswith(("#", "//")) for l in lines
                ):
                    raise ValueError(f"{source}:{line_no} empty or unmatched example")
                result[active] = (
                    description,
                    textwrap.dedent("\n".join(lines)).strip(),
                )
                active = None
            else:
                key, sep, description = tag.partition(" | ")
                if (
                    active
                    or key in result
                    or key not in FEATURES
                    or not sep
                    or not description.strip()
                ):
                    raise ValueError(
                        f"{source}:{line_no} invalid or duplicate feature {key}"
                    )
                active = key
                lines = []
        if active:
            raise ValueError(f"{source} unterminated snippet")
    missing = sorted(FEATURES - result.keys())
    if missing:
        raise ValueError(
            f"{lang} missing {len(missing)} examples: " + ", ".join(missing)
        )
    return result


def pretty(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)


def pages(lang, examples):
    def example(key):
        if lang == "reference":
            return []
        text, code = examples[key]
        return [("p", text), ("code", code)]

    for key, (title, body) in GUIDES.items():
        parts = [("p", body)] + example(key)
        if key == "oauth.authorize":
            parts.append(
                ("schema", pretty(SPEC["components"]["schemas"]["SenderAuthorization"]))
            )
        yield "Essentials", key, title, parts
    for flow in FLOWS:
        key = flow["id"]
        steps = []
        for step in flow["steps"]:
            if "action" in step:
                steps.append("Simulate the patient choosing a pharmacy in the fixture.")
            else:
                action = operation(step["id"])["summary"]
                if step.get("status", 200) >= 400:
                    action += " (expected HTTP " + str(step["status"]) + ")"
                steps.append(action)
        yield (
            "Workflows",
            key,
            flow["title"],
            [
                (
                    "p",
                    "Synthetic scenario. Steps with expected failures test error handling.",
                ),
                ("steps", steps),
            ]
            + example(key),
        )
    for key, m in OPS.items():
        op = operation(key)
        access = {
            "public": "Public registration",
            "app": "OAuth application credentials",
            "installation": "Active OAuth installation",
            "signed": "Signed sender credentials",
            "uniemr": "Eligible UniEMR client",
        }[m["access"]]
        if m["scope"]:
            access += " · " + m["scope"]
        if m["idempotency"] != "unspecified":
            access += " · Idempotency-Key " + m["idempotency"]
        fields = [
            p["in"] + " · " + p["name"] + (" (required)" if p.get("required") else "")
            for p in op["parameters"]
        ]
        body = (
            op.get("requestBody", {})
            .get("content", {})
            .get("application/json", {})
            .get("schema", {})
        )
        for f in body.get("properties", {}):
            fields.append(
                "body · " + f + (" (required)" if f in body.get("required", []) else "")
            )
        parts = [
            ("route", m["method"] + " " + m["path"]),
            ("p", access),
            ("p", "Success · " + ", ".join(map(str, m["statuses"]))),
        ]
        if op.get("description"):
            parts.append(("p", op["description"]))
        if fields:
            parts.append(("fields", fields))
        parts += example(key)
        parts.extend(
            [
                ("p", "Synthetic request example"),
                ("json", pretty(CASES[key])),
                (
                    "schema",
                    pretty(
                        {
                            k: op[k]
                            for k in ["parameters", "requestBody", "responses"]
                            if k in op
                        }
                    ),
                ),
            ]
        )
        yield "Operations", key, op["summary"], parts
    for name, hook in SPEC["webhooks"].items():
        post = hook["post"]
        media = post["requestBody"]["content"]["application/json"]
        yield (
            "Events",
            "event." + name,
            name,
            [
                ("p", post["description"]),
                (
                    "p",
                    "Use the shared webhooks.verify example before parsing this event.",
                ),
                ("json", pretty(media["example"])),
                ("schema", pretty(media["schema"])),
            ],
        )
    for name, model in SPEC["components"]["schemas"].items():
        yield "Models", "model." + name, name, [("json", pretty(model))]


def build(lang="reference", base=ROOT):
    examples = (
        {} if lang == "reference" else snippets(base / "sdks" / lang / "examples", lang)
    )
    title = "Uniscript Sender · " + NAMES[lang] + " reference"
    intro = (
        "Contract "
        + SPEC["info"]["version"]
        + " · Synthetic examples. Confirm conditional requirements in the sandbox before production use."
    )
    md = ["# " + title, intro]
    html = [
        (ROOT / "docgen/header.html").read_text().replace("TITLE", title),
        "<p>" + intro + "</p>",
    ]
    previous = None
    for group, key, name, parts in pages(lang, examples):
        if group != previous:
            html.append("<h2>" + group + "</h2>")
            md.append("## " + group)
            previous = group
        html.append(
            f'<details id="{escape(key)}"><summary>{escape(name)} <small>{escape(key)}</small></summary>'
        )
        md.extend(["### " + name, "`" + key + "`"])
        for kind, text in parts:
            if kind in ("steps", "fields"):
                tag = "ol" if kind == "steps" else "ul"
                html.append(
                    "<"
                    + tag
                    + ">"
                    + "".join("<li>" + escape(v) + "</li>" for v in text)
                    + "</"
                    + tag
                    + ">"
                )
                md.append(
                    "\n".join(("1. " if kind == "steps" else "- ") + v for v in text)
                )
            elif kind == "p":
                html.append("<p>" + escape(text) + "</p>")
                md.append(text)
            else:
                block = "<pre>" + escape(text) + "</pre>"
                if kind == "schema":
                    block = "<details><summary>Schema</summary>" + block + "</details>"
                html.append(block)
                language = (
                    EXT[lang]
                    if kind == "code"
                    else "text"
                    if kind == "route"
                    else "json"
                )
                md.append("```" + language + "\n" + text + "\n```")
        html.append("</details>")
    html.append("</main></body></html>")
    return "\n".join(html), "\n\n".join(md) + "\n"
