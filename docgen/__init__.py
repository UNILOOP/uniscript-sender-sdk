"""Build user-facing references from the same inputs as the conformance suite."""

import base64
from collections import Counter
from functools import lru_cache
import json
import re
import textwrap
from urllib.parse import quote
from html import escape

from conformance.common import OPS, ROOT, SPEC, load, operation
from conformance.fixture import Fixture
from conformance.runner import CASES, FLOWS

STEPS = load("docgen/workflows.json")
QUICK = load("docgen/quickstart.json")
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
                (
                    "p",
                    "Ask a Uniscript administrator to register your OAuth app and issue a client ID and client secret. Include the app and publisher names, exact callback URLs, requested environments, minimum scopes, medication modes, installation requirements and webhook domains.",
                ),
                (
                    "p",
                    "Example request — Please register Example Clinic Connector by Example Health in sandbox with auth:test and pharmacies:read. Our callback is https://integrations.example.com/uniscript/callback. Please send the credentials through a secure channel.",
                ),
                (
                    "p",
                    "Use HTTPS for callbacks. HTTP is allowed only on localhost or 127.0.0.1. Store UNISCRIPT_CLIENT_ID and UNISCRIPT_CLIENT_SECRET on your server. The full secret is shown once. Ask the administrator to rotate a lost secret. Use the sender installation credentials returned after consent to sign API calls.",
                ),
            ]
            parts.append(
                ("schema", pretty(SPEC["components"]["schemas"]["SenderAuthorization"]))
            )
        yield "Essentials", key, title, parts
    for flow in FLOWS:
        key = flow["id"]
        steps = STEPS[key.removeprefix("flow.")]
        yield "Workflows", key, flow["title"], example(key) + [("steps", steps)]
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


@lru_cache(maxsize=None)
def example_result(key):
    case = CASES[key]
    status, result = Fixture().apply(
        key,
        {**case["query"], **case.get("body", {}), **case["path"]},
        {**case["headers"], "X-Uniscript-Key": "example-key"},
    )
    if status not in OPS[key]["statuses"]:
        raise ValueError(f"Unexpected example response for {key} (HTTP {status})")
    if isinstance(result, bytes):
        return status, "Binary evidence file"
    for part in (result, result.get("data")):
        if isinstance(part, dict):
            for field_name in ("secret", "one_time_secret"):
                if field_name in part:
                    part[field_name] = "[redacted]"
    return status, pretty(result)


def sample_response(key):
    return example_result(key)[1]


CALL = re.compile(
    r"\$?(?:client|application|publicClient)(?:(?:\.|->)\w+(?:\(\)(?=\.))?)+"
)
RESOURCES = {
    "oauth": "OAuth",
    "sender-registrations": "Registration",
    "auth": "Authentication",
    "order-selection": "Catalog & pricing",
    "orders": "Orders",
    "order-drafts": "Order drafts",
    "pharmacies": "Pharmacies",
    "drugs": "Drugs",
    "sender": "Sender catalog",
    "fulfillment-requests": "Fulfillment",
    "erx": "eRx",
    "controlled-substance": "Attestations",
    "webhook-endpoints": "Webhook endpoints",
    "webhook-events": "Webhook events",
    "webhook-deliveries": "Webhook deliveries",
    "integrations": "Integrations",
}
# Select one representative result. A workflow can involve several independent calls.
OUTCOME = {
    "connect-and-revoke": "v1.auth.test",
    "catalog-and-pricing": "v1.order-selection.offering-entries.resolution.show.post",
    "dose-and-pharmacy-options": "v1.order-selection.dose-resolution.show.post",
    "submit-and-track": "v1.orders.store",
    "patient-choice": "v1.order-drafts.show",
    "documents-and-attachments": "v1.orders.document-references.index",
    "fulfillment-and-evidence": "v1.fulfillment-requests.store",
    "webhook-lifecycle": "v1.webhook-endpoints.health",
    "erx-acceptance": "v1.erx.messages.store",
    "direct-access": "v1.auth.test",
    "discovery": "v1.order-selection.pharmacy-locations.catalog.index",
    "uniemr": "v1.integrations.uniemr.webhook.update",
}
LANG_ORDER = ("python", "node", "ruby", "go", "java", "php", "dotnet", "reference")
FILES = dict(
    python="quickstart.py",
    node="quickstart.mjs",
    ruby="quickstart.rb",
    go="main.go",
    java="CheckSender.java",
    php="quickstart.php",
    dotnet="Program.cs",
)
DOC = ROOT / "docgen"


def icon(name):
    if name == "reference":
        return '<b class="http">&lt;/&gt;</b>'
    file = {"node": "nodejs", "dotnet": "dotnetcore"}.get(name, name)
    data = base64.b64encode((DOC / "icons" / (file + ".svg")).read_bytes()).decode()
    return f'<img alt="" width="21" height="21" src="data:image/svg+xml;base64,{data}">'


def method(code):
    match = CALL.search(code)
    if not match:
        raise ValueError("SDK operation has no identifiable call")
    return match[0]


def usage(lang, code, field):
    # Preserve the exact SDK call while showing how to consume its result.
    if lang == "go":
        return code.replace("return client.", "response, err := client.", 1) + (
            "\nif err != nil { return nil, err }\nreturn response, nil"
        )
    if lang == "node":
        code = code.replace("return await ", "const response = await ", 1)
    if lang == "dotnet":
        code = code.replace("return await ", "var response = await ", 1)
    if lang == "ruby":
        code = "response = " + code
    assignment = {
        "ruby": "data = ",
        "python": "data = ",
        "node": "const data = ",
        "java": "var data = ",
        "dotnet": "var data = ",
        "php": "$data = ",
    }[lang]
    return (
        code + "\n" + assignment + field + ("" if lang in ("python", "ruby") else ";")
    )


def returns(lang, key, result):
    binary = key.endswith(".evidence")
    wrapped = not binary and "data" in json.loads(result)
    access = {
        "ruby": ("response.data", "response.body"),
        "python": ("response.data", "response.body"),
        "node": ("response.body.data", "response.body"),
        "java": ("result.data()", "result.body()"),
        "php": ("$response->data()", "$response->body"),
        "dotnet": ("response.Data", "response.Body"),
        "go": ("response.Data", "response.Raw"),
    }
    field = access[lang][0 if wrapped else 1]
    if binary:
        field = {"java": "result.bytes()", "dotnet": "response.Bytes"}.get(lang, field)
        return (
            field,
            "Read the downloaded bytes directly. Do not parse the evidence file as JSON.",
        )
    if key == "v1.orders.store":
        return (
            field,
            "Save the order UUID and status. If the order UUID is null, follow the draft until the patient chooses a pharmacy.",
        )
    if key in (
        "oauth.token",
        "v1.webhook-endpoints.store",
        "v1.webhook-endpoints.rotate-secret",
        "v1.integrations.uniemr.webhook.update",
    ):
        return (
            field,
            "Store any one-time secret securely before discarding this response. Secrets are hidden in the example.",
        )
    data = json.loads(result)
    data = data.get("data", data)
    if isinstance(data, list):
        return (
            field,
            "Read the returned list. An empty list is valid. Check the response metadata for pagination.",
        )
    if isinstance(data, dict) and data:
        return field, "Example fields include " + ", ".join(list(data)[:4]) + "."
    return field, "Check the response status before continuing."


def fragment(call):
    return quote(call, safe=".$_()-")


def panel(label, text, language="", badge=""):
    return (
        f"<figure><figcaption><span>{escape(label)}</span>"
        + (f"<em>{escape(badge)}</em>" if badge else "")
        + '<button type="button" aria-label="Copy code">Copy</button></figcaption>'
        + f'<pre data-lang="{language}" tabindex="0">{escape(text)}</pre></figure>'
    )


def sdk_tabs(lang, languages):
    return (
        '<div class="tabs">'
        + "".join(
            f'<a href="{escape(languages[k])}#setup"'
            + (' aria-current="page"' if k == lang else "")
            + f">{icon(k)}{NAMES[k]}</a>"
            for k in LANG_ORDER
            if k in languages
        )
        + "</div>"
    )


def quickstart(lang, languages, md, calls):
    start = (
        '<div class="hero"><div><div class="tag">Quickstart</div><h1>Get started</h1>'
        "<p>Connect your application to Uniscript, explore pharmacy options, and submit your first order.</p></div>"
        '<div aria-hidden="true">'
        + (DOC / "hero.svg").read_text()
        + "</div></div>"
        + sdk_tabs(lang, languages)
    )
    if lang == "reference":
        return start + (
            "<h2>HTTP reference</h2><p>Choose a language above for SDK functions. "
            'For a custom client, start with <a href="#signing">request signing</a> and '
            '<a href="#v1.auth.test">test your credentials</a>.</p>'
        )
    guide = (ROOT / "sdks" / lang / "README.md").read_text()
    install = guide.split("## Install from GitHub Releases\n\n", 1)[1]
    note, commands = install.split("```sh\n", 1)
    commands = commands.split("```", 1)[0].strip()
    hosted = (
        guide.split("## Hosted environments\n\n", 1)[1].split("\n## ", 1)[0].strip()
    )
    md.extend([note.strip(), "```sh\n" + commands + "\n```"])
    setup = panel("Terminal", commands, "sh")
    if lang == "java":
        dependency = guide.split("```xml\n", 1)[1].split("```", 1)[0].strip()
        setup += panel("Maven dependency", dependency)
        md.append("```xml\n" + dependency + "\n```")
    md.extend(
        [
            hosted,
            "#### Test your connection",
            "```" + EXT[lang] + "\n" + QUICK[lang] + "\n```",
        ]
    )
    return (
        start + '<ol class="start"><li><h2>Install the ' + NAMES[lang] + " SDK</h2>"
        "<p>Run this in your project directory. "
        + escape(note.strip())
        + "</p>"
        + setup
        + "</li><li><h2>Make your first request</h2><p>Create a sandbox key with <code>auth:test</code> in "
        '<a href="https://dev.uniscript.com/">Uniscript development ↗</a>. Set <code>UNISCRIPT_KEY</code> and '
        "<code>UNISCRIPT_SECRET</code> on your server. Connecting other organizations? "
        '<a href="#oauth.authorize">Set up OAuth instead →</a></p>'
        + panel(FILES[lang], QUICK[lang], lang)
        + '<p>Check that <a href="#v1.auth.test"><code>'
        + escape(calls["v1.auth.test"])
        + "</code></a> returns <code>authenticated: true</code> in the sandbox.</p>"
        + "<details><summary>Show the sample response</summary>"
        + panel("Response", sample_response("v1.auth.test"), "json", "200")
        + "</details>"
        + '</li><li><h2>Choose a workflow</h2><div class="cards">'
        + "".join(
            f'<a href="#flow.{k}">{label}<span>→</span></a>'
            for k, label in [
                ("catalog-and-pricing", "Compare prices"),
                ("dose-and-pharmacy-options", "Resolve a dose"),
                ("submit-and-track", "Submit an order"),
                ("webhook-lifecycle", "Handle webhooks"),
            ]
        )
        + '</div><a class="all" href="#workflows">Browse all workflows →</a></li></ol><h2>Hosted environments</h2><p>'
        + escape(hosted).replace("\n\n", "</p><p>")
        + "</p>"
    )


def index_pages(lang, calls):
    yield (
        '<article id="workflows"><div class="tag">'
        + NAMES[lang]
        + "</div><h1>Workflows</h1>"
        '<p>Pick a task for a step-by-step guide, sample code and response.</p><div class="cards index">'
        + "".join(
            f'<a href="#{flow["id"]}"><strong>{escape(flow["title"])} →</strong>'
            f"<small>{len(STEPS[flow['id'][5:]])} steps</small></a>"
            for flow in FLOWS
        )
        + "</div></article>"
    )
    groups = {}
    for key, meta in OPS.items():
        section = RESOURCES[key.removeprefix("v1.").split(".")[0]]
        label = calls.get(key, meta["method"] + " " + meta["path"])
        groups.setdefault(section, []).append(
            f'<a href="#{key}"><code>{escape(label)}</code><span>{escape(operation(key)["summary"])}</span></a>'
        )
    yield (
        '<article id="methods"><div class="tag">'
        + NAMES[lang]
        + "</div><h1>"
        + ("SDK reference" if calls else "HTTP reference")
        + "</h1>"
        "<p>Select a function to see its inputs, usage and sample response.</p>"
        + "".join(
            "<h2>"
            + escape(group)
            + '</h2><div class="methods">'
            + "".join(items)
            + "</div>"
            for group, items in groups.items()
        )
        + "</article>"
    )


def build(lang="reference", base=ROOT, languages=None):
    examples = (
        {} if lang == "reference" else snippets(base / "sdks" / lang / "examples", lang)
    )
    calls = {k: method(examples[k][1]) for k in OPS} if examples else {}
    frequency = Counter(calls.values())
    aliases = {
        key: fragment(call) for key, call in calls.items() if frequency[call] == 1
    }
    title = "Uniscript Sender · " + NAMES[lang] + " reference"
    md = ["# " + title, "Synthetic examples. Use sandbox credentials for testing."]
    html = [
        (DOC / "header.html").read_text().replace("TITLE", title),
        "<!-- Devicon language icons\n" + (DOC / "icons/LICENSE").read_text() + "-->",
        f'<header data-title="{title}"><button id="menu" aria-label="Menu" aria-expanded="false">☰</button>'
        '<a class="brand" href="#setup"><svg width="30" height="30" viewBox="0 0 32 32"><rect width="32" height="32" rx="9" fill="#6250ed"/>'
        '<path d="M8 8v8a8 8 0 0 0 16 0v-5M16 7v9" stroke="white" stroke-width="4" stroke-linecap="round" fill="none"/></svg>Uniscript <span>Docs</span></a>'
        '<div class="sections"><a href="#setup">Guides</a><a href="#workflows">Workflows</a><a href="#methods">SDK reference</a><a href="#webhooks.verify">Webhooks</a></div>'
        '<a class="repo" href="https://github.com/UNILOOP/uniscript-sender-sdk">GitHub ↗</a><div class="lang">'
        + icon(lang),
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
        html.append(NAMES[lang])
    html.append(
        '</div></header><aside><div class="search"><input type="search" placeholder="Search docs" aria-label="Search reference"><kbd>/</kbd></div><nav>'
    )
    all_pages = list(pages(lang, examples))
    content, navigation = [], {}
    previous = None
    for index, (group, key, name, parts) in enumerate(all_pages):
        if group != previous:
            md.append("## " + group)
            previous = group
        route = next((v for k, v in parts if k == "route"), "")
        call = calls.get(key, "")
        section = group
        if key in OPS:
            section = RESOURCES[key.removeprefix("v1.").split(".")[0]]
        nav_name = name
        if call:
            nav_name = call.split("->" if lang == "php" else ".", 2)[-1]
            nav_name = re.sub(r"(?<=[_.])|(?<=[a-z])(?=[A-Z])", "​", nav_name)
        navigation.setdefault((group, section), []).append(
            f'<a href="#{escape(key)}" data-path="{escape(route + " " + name + " " + call)}" title="{escape(name)}">'
            + escape(nav_name).replace("​", "<wbr>")
            + "</a>"
        )
        md.extend(["### " + name, "`" + key + "`"])
        if call:
            md.append("**Method** `" + call + "`")
        prose, side, low = [], [], []
        if key == "setup":
            prose.append(quickstart(lang, languages or {}, md, calls))
        if call:
            anchor = f' id="{aliases[key]}"' if key in aliases else ""
            display = escape(call).replace(".", ".<wbr>").replace("-&gt;", "-&gt;<wbr>")
            prose.append(
                f'<div class="signature"><code{anchor}>' + display + "</code></div>"
            )
            returns_field, description = returns(lang, key, sample_response(key))
            md.extend(["**Returns** `" + returns_field + "`. " + description])
            if lang == "go":
                prose.append(
                    "<p>Use this call inside a function returning <code>(*uniscript.Response, error)</code>.</p>"
                )
        for kind, text in parts:
            if kind == "steps":
                rows = []
                for target, step, explanation in text:
                    link = calls.get(target) or (
                        operation(target)["summary"]
                        if target in OPS
                        else GUIDES[target][0]
                    )
                    rows.append(
                        f"<li><h3>{escape(step)}</h3><p>{escape(explanation)}</p>"
                        f'<a href="#{target}"><code>{escape(link)}</code> →</a></li>'
                    )
                    md.append(f"1. **{step}** {explanation} `{link}`")
                prose.append('<ol class="steps">' + "".join(rows) + "</ol>")
                continue
            if kind == "fields":
                rows = []
                for item in sorted(text, key=lambda item: " · required" not in item):
                    field_name, _, extra = item.partition(" · ")
                    rows.append(
                        "<li><code>"
                        + escape(field_name)
                        + "</code> <small>"
                        + escape(extra.removesuffix(" · required"))
                        + "</small>"
                        + ("<em>required</em>" if item.endswith(" · required") else "")
                        + "</li>"
                    )
                prose.append(
                    '<h2>Parameters</h2><ul class="fields">' + "".join(rows) + "</ul>"
                )
                md.append("\n".join("- " + item for item in text))
                continue
            if kind == "p":
                if not (key == "setup" and examples) and not (
                    call and text == examples[key][0]
                ):
                    para = (
                        "<p>"
                        + escape(text).replace(
                            "webhooks.verify",
                            '<a href="#webhooks.verify">webhook verification</a>',
                        )
                        + "</p>"
                    )
                    if len(text) > 750:
                        para = (
                            "<details><summary>Usage notes</summary>"
                            + para
                            + "</details>"
                        )
                    prose.append(para)
                md.append(text)
                continue
            label = {
                "route": "HTTP endpoint",
                "request": "Example request",
                "response": "Example response",
                "code": NAMES[lang] + " example",
                "json": "JSON",
                "schema": "JSON schema",
            }[kind]
            syntax = lang if kind == "code" else "text" if kind == "route" else "json"
            if kind == "code" and call:
                text = usage(lang, text, returns_field)
            md.extend(
                [
                    "**" + label + "**",
                    "```" + EXT.get(syntax, syntax) + "\n" + text + "\n```",
                ]
            )
            if kind == "route":
                (low if call else prose).append(
                    '<pre class="route">' + escape(text) + "</pre>"
                )
            elif kind == "schema" or (call and kind == "request"):
                low.append(panel(label, text, syntax))
            elif kind == "response":
                side.append(panel(label, text, syntax, str(example_result(key)[0])))
            elif kind != "code" or key != "setup":
                side.append(panel(label, text, syntax))
        if key.startswith("flow."):
            outcome = OUTCOME.get(key[5:])
            if outcome:
                status, result = example_result(outcome)
                label = calls.get(outcome, operation(outcome)["summary"])
                side.append(
                    f'<a class="result" href="#{outcome}">Sample result · {escape(label)} →</a>'
                )
                side.append(panel("Response", result, "json", str(status)))
                md.extend(
                    [f"**Sample result · {label}**", "```json\n" + result + "\n```"]
                )
            else:
                prose.append(
                    "<p>Test this only with disposable sandbox credentials. A revoked key returns 401.</p>"
                )
                side.append(
                    panel(
                        "Error response",
                        pretty({"error": "invalid_grant"}),
                        "json",
                        "400",
                    )
                )
        if call:
            result_note = (
                '<div class="returns"><h2>Returns</h2><code>'
                + escape(returns_field)
                + "</code><p>"
                + escape(description)
                + "</p></div>"
            )
            pos = next(
                (
                    i
                    for i, block in enumerate(prose)
                    if block.startswith("<h2>Parameters")
                ),
                len(prose),
            )
            prose.insert(pos, result_note)
        if key in OPS:
            related = [f for f in FLOWS if any(s.get("id") == key for s in f["steps"])]
            if related:
                prose.append(
                    "<h2>Related workflows</h2>"
                    + "".join(
                        f'<a class="related" href="#{f["id"]}">{escape(f["title"])} →</a>'
                        for f in related
                    )
                )
            if not any(kind == "fields" for kind, _ in parts):
                prose.insert(1 if call else 2, "<p>No request parameters required.</p>")
        if low:
            side.append(
                "<details><summary>"
                + ("HTTP details and schema" if call else "View schema")
                + "</summary>"
                + "".join(low)
                + "</details>"
            )
        if key == "setup" and examples:
            # Retain the original SDK setup excerpt for offline references.
            prose.append(
                "<details><summary>SDK setup excerpt</summary>"
                + panel(NAMES[lang], examples[key][1], lang)
                + "</details>"
            )
        after = all_pages[index + 1 : index + 2]
        next_link = (
            f'<a href="#{after[0][1]}">{escape(after[0][2])} →</a>' if after else ""
        )
        heading = (
            ""
            if key == "setup"
            else f'<div class="tag">{escape(section)}</div><h1>{escape(name)}</h1>'
        )
        content.append(
            f'<article id="{escape(key)}">'
            + heading
            + '<div class="grid"><div>'
            + "".join(prose)
            + '</div><div class="examples">'
            + "".join(side)
            + "</div></div><footer><small>Synthetic examples</small>"
            + next_link
            + "</footer></article>"
        )
    content.extend(index_pages(lang, calls))
    for (group, section), items in navigation.items():
        if group == "Operations" and section == "OAuth":
            html.append('<h3><a href="#methods">SDK reference</a></h3>')
        if group in ("Essentials", "Workflows"):
            label = (
                '<a href="#workflows">Workflows</a>' if group == "Workflows" else group
            )
            html.append(f"<section><h3>{label}</h3>" + "".join(items) + "</section>")
        else:
            html.append(
                "<section><details><summary>"
                + escape(section)
                + "</summary>"
                + "".join(items)
                + "</details></section>"
            )
    html.append('</nav><p id="empty" hidden>No matching entries</p></aside><main>')
    html.extend(content)
    html.append(
        "</main><script>"
        + (DOC / "navigation.js").read_text()
        + "</script></body></html>"
    )
    # Existing bookmarks and language changes still resolve via the shared operation ID.
    document = re.sub(
        r'href="#([^"]+)"',
        lambda match: 'href="#' + aliases.get(match[1], match[1]) + '"',
        "\n".join(html),
    )
    return document, "\n\n".join(md) + "\n"
