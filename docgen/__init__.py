"""Build user-facing references from the same inputs as the conformance suite."""

import json
import re
import textwrap
from html import escape

from conformance.common import OPS, ROOT, SPEC, load, operation
from conformance.fixture import Fixture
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
            parts[:0] = [
                ("p", "Ask a Uniscript administrator to register your OAuth app and issue a client ID and client secret. Include the app and publisher names, exact callback URLs, requested environments, minimum scopes, medication modes, installation requirements and webhook domains."),
                ("p", "Example request — Please register Example Clinic Connector by Example Health in sandbox with auth:test and pharmacies:read. Our callback is https://integrations.example.com/uniscript/callback. Please send the credentials through a secure channel."),
                ("p", "Use HTTPS for callbacks. HTTP is allowed only on localhost or 127.0.0.1. Store UNISCRIPT_CLIENT_ID and UNISCRIPT_CLIENT_SECRET on your server. The full secret is shown once. Ask the administrator to rotate a lost secret. Use the sender installation credentials returned after consent to sign API calls."),
            ]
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
            field(p["in"], p["name"], p["schema"], p.get("required"))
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
                field("body", f, body["properties"][f], f in body.get("required", []))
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
                ("request", pretty(CASES[key])),
                ("response", sample_response(key)),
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


def field(location, name, schema, required):
    kind = schema.get("type") or schema.get("$ref", "value").split("/")[-1]
    if isinstance(kind, list):
        kind = " | ".join(kind)
    return f"{name} · {location} · {kind}" + (" · required" if required else "")


def sample_response(key):
    case = CASES[key]
    status, result = Fixture().apply(
        key,
        {**case["query"], **case.get("body", {}), **case["path"]},
        {**case["headers"], "X-Uniscript-Key": "example-key"},
    )
    if status not in OPS[key]["statuses"]:
        raise ValueError(f"Unexpected example response for {key} (HTTP {status})")
    if isinstance(result, bytes):
        return "HTTP " + str(status) + " · Binary evidence file"
    for part in (result, result.get("data")):
        if isinstance(part, dict):
            for field_name in ("secret", "one_time_secret"):
                if field_name in part:
                    part[field_name] = "[redacted]"
    return pretty(result)


def panel(label, text):
    return f'<figure><figcaption>{escape(label)}<button type="button">Copy</button></figcaption><pre>{escape(text)}</pre></figure>'


def build(lang="reference", base=ROOT, languages=None):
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
        f'<header data-title="{title}"><button id="menu" aria-expanded="false">Menu</button><a class="brand" href="#setup"><b>U</b> Uniscript <span>Sender</span></a><div class="lang"><small>API reference · {SPEC["info"]["version"]}</small>',
    ]
    if languages:
        html.append(
            '<select aria-label="Language">'
            + "".join(
                f'<option value="{escape(url)}"'
                + (" selected" if key == lang else "")
                + ">"
                + NAMES[key]
                + "</option>"
                for key, url in languages.items()
            )
            + "</select>"
        )
    else:
        html.append("<strong>" + NAMES[lang] + "</strong>")
    html.append(
        '</div></header><aside><div class="search"><input type="search" placeholder="Search reference    /" aria-label="Search reference"></div><nav>'
    )
    content = []
    labels = {
        "code": NAMES[lang],
        "request": "Example request",
        "response": "Example response",
        "schema": "JSON schema",
        "json": "JSON",
    }
    all_pages = list(pages(lang, examples))
    previous = None
    for index, (group, key, name, parts) in enumerate(all_pages):
        if group != previous:
            if previous:
                html.append("</section>")
            html.append("<section><h3>" + group + "</h3>")
            md.append("## " + group)
            previous = group
        route = next((text for kind, text in parts if kind == "route"), "")
        html.append(
            f'<a href="#{escape(key)}" data-path="{escape(route)}">{escape(name)}</a>'
        )
        md.extend(["### " + name, "`" + key + "`"])
        prose = []
        side = []
        if key == "setup":
            prose.append("<p>" + intro + "</p>")
            if lang != "reference":
                guide = (ROOT / "sdks" / lang / "README.md").read_text()
                install = guide.split("## Install from GitHub Releases\n\n", 1)[1]
                note, commands = install.split("```sh\n", 1)
                commands = commands.split("```", 1)[0].strip()
                prose.append("<p>" + escape(note.replace("`", "")) + "</p>")
                side.append(panel("Install from GitHub Releases", commands))
                md.extend([note.strip(), "```sh\n" + commands + "\n```"])
                hosted = guide.split("## Hosted environments\n\n", 1)[1].split("\n## ", 1)[0].strip()
                prose.append("<h2>Hosted environments</h2>" + "".join(
                    "<p>" + escape(line) + "</p>" for line in hosted.split("\n\n")
                ))
                md.append(hosted)
                if lang == "java":
                    dependency = guide.split("```xml\n", 1)[1].split("```", 1)[0].strip()
                    side.append(panel("Maven dependency · match the downloaded version", dependency))
                    md.append("```xml\n" + dependency + "\n```")
        for kind, text in parts:
            if kind in ("steps", "fields"):
                tag = "ol" if kind == "steps" else "ul"
                rows = []
                for i, item in enumerate(text):
                    if kind == "fields":
                        field_name, _, extra = item.partition(" · ")
                        row = (
                            "<code>" + escape(field_name) + "</code> · " + escape(extra)
                        )
                    else:
                        step = next(flow for flow in FLOWS if flow["id"] == key)[
                            "steps"
                        ][i]
                        row = (
                            f'<a href="#{step["id"]}">{escape(item)}</a>'
                            if "id" in step
                            else escape(item)
                        )
                    rows.append("<li>" + row + "</li>")
                prose.append(
                    ("<h2>Parameters</h2>" if kind == "fields" else "")
                    + "<"
                    + tag
                    + ">"
                    + "".join(rows)
                    + "</"
                    + tag
                    + ">"
                )
                md.append(
                    "\n".join(("1. " if kind == "steps" else "- ") + v for v in text)
                )
            elif kind == "p":
                prose.append(
                    "<p>"
                    + escape(text).replace(
                        "webhooks.verify",
                        '<a href="#webhooks.verify">webhooks.verify</a>',
                    )
                    + "</p>"
                )
                md.append(text)
            else:
                if kind == "route":
                    prose.append('<pre class="route">' + escape(text) + "</pre>")
                else:
                    block = panel(labels[kind], text)
                    if kind == "schema":
                        block = (
                            "<details><summary>View schema</summary>"
                            + block
                            + "</details>"
                        )
                    side.append(block)
                if kind in ("request", "response", "schema"):
                    md.append("**" + labels[kind] + "**")
                language = (
                    EXT[lang]
                    if kind == "code"
                    else "text"
                    if kind == "route" or text.startswith("HTTP ")
                    else "json"
                )
                md.append("```" + language + "\n" + text + "\n```")
        after = all_pages[index + 1 : index + 2]
        next_link = (
            f'<a href="#{after[0][1]}">{escape(after[0][2])} →</a>' if after else ""
        )
        content.append(
            f'<article id="{escape(key)}"><div class="tag">{group} / {NAMES[lang]}</div><h1>{escape(name)}</h1><div class="identifier">{escape(key)}</div>'
            + '<div class="grid"><div>'
            + "".join(prose)
            + "</div><div>"
            + "".join(side)
            + "</div></div>"
            + "<footer><small>Synthetic examples</small>"
            + next_link
            + "</footer></article>"
        )
    html.append(
        '</section></nav><p id="empty" hidden>No matching entries</p></aside><main>'
    )
    html.extend(content)
    html.append(
        "</main><script>"
        + (ROOT / "docgen/navigation.js").read_text()
        + "</script></body></html>"
    )
    return "\n".join(html), "\n\n".join(md) + "\n"
