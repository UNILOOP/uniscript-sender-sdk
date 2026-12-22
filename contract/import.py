"""Build a deterministic sender subset from two exported JSON files. No app access."""

import copy
import json
import re
import sys
from pathlib import Path

folder = Path(__file__).parent
routes, upstream = [json.loads(Path(f).read_text()) for f in sys.argv[1:3]]
version = "0.1.0"
string = {"type": "string"}
uuid = dict(string, format="uuid")


def sender_constraints(name, schema):
    """Laravel's accepted and required_without rules are missing from the export."""
    accepted = {
        "v1.fulfillment-requests.accept-quote": ["confirmed"],
        "v1.erx.inbound.store": ["no_phi_attestation", "no_licensed_content_attestation"],
        "v1.controlled-substance.attestation-gate.store": [
            "controlled_substance", "no_phi_attestation", "no_raw_epcs_signature_attestation",
            "no_identity_factor_secret_attestation", "no_raw_pdmp_results_attestation",
        ],
    }
    for field in accepted.get(name, []):
        schema["properties"][field] = {"type": "boolean", "const": True}
        if field not in schema["required"]:
            schema["required"].append(field)
    if name == "v1.fulfillment-requests.update-evidence":
        schema["anyOf"] = [
            {"required": ["remove_uuids"]}, {"required": ["evidence_attachments"]}
        ]


def obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required)}


def ref(name):
    return {"$ref": "#/components/schemas/" + name}


def content(schema):
    return {"content": {"application/json": {"schema": schema}}}


def response(schema, description="Success"):
    return dict(content(schema), description=description)


def expand(schema):
    if "$ref" in schema:
        return copy.deepcopy(
            upstream["components"]["schemas"][schema["$ref"].split("/")[-1]]
        )
    return schema


def body(op):
    return expand(op["requestBody"]["content"]["application/json"]["schema"])


def param(key, schema, required=False, location="query"):
    return {"in": location, "name": key, "schema": schema, "required": required}


def query_schema(params):
    q = [p for p in params if p["in"] == "query"]
    return obj(
        {p["name"].removesuffix("[]"): p["schema"] for p in q},
        [p["name"].removesuffix("[]") for p in q if p.get("required")],
    )


def envelope(schema):
    return obj(
        {"data": schema, "meta": ref("SenderMeta"), "links": {"type": "object"}},
        ["data", "meta"],
    )


def array(schema):
    return {"type": "array", "items": schema}


schemas = {
    "SenderMeta": obj(
        {
            "request_id": string,
            "pagination": {"type": "object"},
            "idempotency": obj({"replayed": {"type": "boolean"}}),
            "next_before": {"type": ["integer", "null"]},
            "retryable": {"type": "boolean"},
            "retry_after": {"type": "integer"},
        }
    ),
    "SenderError": obj(
        {
            "message": string,
            "code": string,
            "errors": {"type": ["object", "array"]},
            "meta": ref("SenderMeta"),
            "details": {},
        }
    ),
    "OAuthError": obj({"error": string, "error_description": string}, ["error"]),
    "SenderGrant": obj(
        {
            "token_type": {"const": "uniscript_hmac"},
            "key_identifier": string,
            "secret": string,
            "environment": {"enum": ["sandbox", "production"]},
            "connection_id": uuid,
            "scope": string,
            "organization": obj({"id": uuid, "name": string}),
            "signing": {"type": "object"},
            "installation_id": {"type": ["string", "null"]},
            "installation_uuid": {"type": ["string", "null"]},
            "medication_mode": {"type": ["string", "null"]},
        },
        ["token_type", "key_identifier", "secret", "connection_id", "environment"],
    ),
    "SenderAuthorization": obj(
        {
            "client_id": string,
            "response_type": {"const": "code"},
            "redirect_uri": string,
            "state": dict(string, minLength=1, maxLength=500),
            "code_challenge_method": {"const": "S256"},
            "code_challenge": dict(string, minLength=43, maxLength=128),
            "scope": dict(string, minLength=1),
            "environment": {"enum": ["sandbox", "production"]},
            "installation_id": uuid,
            "organization_hint": string,
            "medication_mode": {"enum": ["standard", "otc_only"]},
        },
        [
            "client_id",
            "response_type",
            "redirect_uri",
            "state",
            "code_challenge_method",
            "code_challenge",
            "scope",
        ],
    ),
    "SenderCatalog": obj(
        {
            "uuid": uuid,
            "name": string,
            "entries": array(
                obj({"uuid": uuid, "dose_fulfillment": {"type": ["object", "null"]}})
            ),
        }
    ),
    "SenderOption": obj(
        {
            "option_uuid": uuid,
            "offering_option_uuid": uuid,
            "pharmacy_location_uuid": uuid,
            "eligible": {"type": "boolean"},
            "location": obj({"uuid": uuid, "display_name": string}),
            "plan": {"type": ["object", "null"]},
            "pricing": {
                "type": ["object", "null"],
                "properties": {
                    k: {"type": ["string", "null"]}
                    for k in ["unit_amount", "total", "course_total", "shipping_amount", "quantity"]
                }
                | {"currency": string, "shipping_included": {"type": ["boolean", "null"]}},
            },
        }
    ),
    "SenderResolution": obj(
        {
            "entry": {"type": "object"},
            "catalog": {"type": "object"},
            "selected_option_uuid": {"type": ["string", "null"]},
            "candidates": array(ref("SenderOption")),
            "resolution_strategy": string,
            "selected_option": {"anyOf": [ref("SenderOption"), {"type": "null"}]},
        }
    ),
    "SenderDose": obj(
        {
            "dose_variations": array({"type": "object"}),
            "dose_variation": {"type": ["object", "null"]},
            "custom_dose": {"type": "boolean"},
            "options": array(ref("SenderOption")),
            "blockers": array({}),
        }
    ),
    "SenderIntake": {
        "oneOf": [
            obj(
                {"order_uuid": uuid, "status": string, "external_order_id": string},
                ["order_uuid"],
            ),
            obj(
                {
                    "status": {"const": "awaiting_patient_selection"},
                    "order_uuid": {"type": "null"},
                    "order_draft": obj({"uuid": uuid}),
                    "patient_selection": {"type": "object"},
                },
                ["status", "order_uuid", "order_draft", "patient_selection"],
            ),
        ]
    },
}


# Optional fields reflect sender resource serializers. Keep additional fields open.
def resource(fields):
    props = {}
    for token in fields.split():
        field, _, kind = token.partition(":")
        props[field] = {"type": [kind or "string", "null"]} if kind != "any" else {}
    return obj(props)


models = {
    "SenderOrder": "order_uuid external_order_id status links:object otc_cycle:object",
    "SenderFulfillment": "uuid source_order_uuid fulfillment_order_uuid status version:integer pharmacy_location_uuid items:array quote:any evidence:array options:array actions:array",
    "SenderEndpoint": "uuid external_id name url environment status subscriptions:array health secret_version:integer updated_at",
    "SenderDelivery": "uuid event_id event_type status is_test:boolean attempt_count:integer http_status:integer created_at delivered_at",
    "SenderPharmacy": "location_uuid organization_uuid pharmacy_profile_uuid location_key display_name",
    "SenderMessage": "message_uuid uuid transaction_uuid references:object standard:object environment version transaction_type status:object validation_status processing_status current_state",
    "SenderAmendment": "order_uuid amendment_uuid reason_code status request_id requested_at",
    "SenderDocument": "uuid order_uuid status mapped_document_type document_format source_system",
    "SenderCatalogItem": "uuid display_name type status is_otc:boolean requires_prescription:boolean pharmacy_drug_item_uuid",
    "SenderReroute": "order_uuid reroute_request_uuid reroute_status order_status decision_code",
}
schemas.update({k: resource(fields) for k, fields in models.items()})


def response_data(name):
    k = name.removeprefix("v1.")
    shared = {
        "orders": "SenderOrder",
        "pharmacies": "SenderPharmacy",
        "orders.amendments": "SenderAmendment",
        "orders.document-references": "SenderDocument",
        "fulfillment-requests": "SenderFulfillment",
    }
    for prefix, model in shared.items():
        if k == prefix + ".index":
            return array(ref(model))
        if k == prefix + ".show":
            return ref(model)
    if k.startswith("fulfillment-requests.") and k != "fulfillment-requests.preview":
        return ref("SenderFulfillment")
    if k.startswith("orders.attachments."):
        return resource("uuid order_uuid restricted:object document_references:array")
    if k.startswith(("erx.messages.", "erx.transactions.", "erx.inbound.")):
        return ref("SenderMessage")
    if k in [
        "drugs.search",
        "sender.pharmacy-catalog.search",
        "order-selection.pharmacy-locations.catalog.index",
        "order-selection.drugs.search",
    ]:
        return array(ref("SenderCatalogItem"))
    return {
        "sender-registrations.store": resource(
            "uuid sender_type sender_mode verification_status"
        ),
        "controlled-substance.attestation-gate.store": resource(
            "accepted:boolean domain_processing_deferred:boolean envelope:any pdmp_metadata:any"
        ),
        "drugs.availability.index": array(
            resource("uuid status source visibility match_type public_quantity:any")
        ),
        "drugs.alternatives.index": array(
            resource("group_type label result_count:integer mappings:array")
        ),
        "pharmacies.capabilities.index": array(
            resource("capability_type label is_fulfillment_mode:boolean")
        ),
        "erx.pharmacies.capabilities.show": resource(
            "uuid environment supported_versions:array epcs_ready:boolean"
        ),
        "erx.pharmacies.routing-profile.show": resource(
            "pharmacy_uuid routing_profile:any"
        ),
        "order-drafts.index": array(
            resource("uuid external_order_id status created_at")
        ),
        "order-selection.pharmacy-locations.index": array(
            resource("uuid display_name city state accepting_orders:boolean")
        ),
        "order-selection.drugs.fulfillment-options.index": array(
            resource("type option:object")
        ),
        "fulfillment-requests.preview": resource(
            "options:array patient_version:integer blocker"
        ),
        "orders.amendments.store": ref("SenderAmendment"),
        "orders.document-references.store": ref("SenderDocument"),
        "orders.document-references.expire": ref("SenderDocument"),
        "orders.cancel": resource(
            "order_uuid order_status cancellation_request_uuid cancellation_status duplicate:boolean"
        ),
        "orders.reroute": resource(
            "applied:boolean allowed:boolean pending_support_approval:boolean reroute_request:any route:any"
        ),
        "orders.reroutes.index": array(ref("SenderReroute")),
        "orders.fulfillment": resource(
            "order_uuid lifecycle_events:array history:object"
        ),
        "orders.fulfillment-eligibility": resource("eligible:boolean options:array"),
        "orders.prescription-schedule.update": resource("revision:integer starts_on"),
        "webhook-endpoints.index": array(ref("SenderEndpoint")),
        "webhook-endpoints.deliveries": array(ref("SenderDelivery")),
        "webhook-endpoints.test": ref("SenderDelivery"),
        "webhook-deliveries.replay": ref("SenderDelivery"),
        "webhook-events.index": array(resource("event_type contract_version")),
        "integrations.uniemr.webhook.update": resource(
            "endpoint:object one_time_secret:object"
        ),
    }.get(k)


schemes = {"app": {"type": "http", "scheme": "basic"}}
for k in ("Key", "Timestamp", "Nonce", "Environment", "Signature"):
    schemes[k] = {"type": "apiKey", "in": "header", "name": "X-Uniscript-" + k}
spec = {
    "openapi": "3.1.0",
    "servers": [
        {"description": "Development (sandbox)", "url": "https://dev.uniscript.com"},
        {"description": "Production", "url": "https://app.uniscript.com"},
    ],
    "info": {"title": "Uniscript Sender", "version": version},
    "x-source-revision": sys.argv[3],
    "x-authorize": {
        "path": "/oauth/authorize",
        "method": "GET",
        "query": ref("SenderAuthorization"),
    },
    "paths": {},
    "components": {"schemas": schemas, "securitySchemes": schemes},
    "webhooks": upstream["webhooks"],
}
titles = json.loads((folder / "titles.json").read_text())
manifest = {}
for route in routes:
    path = "/" + route["uri"].replace(":uuid}", "}")
    auth = next(
        (x for x in route["middleware"] if x.startswith("api.client.auth")), None
    )
    if not auth and path not in [
        "/api/oauth/token",
        "/api/oauth/revoke",
        "/api/sender-registrations",
    ]:
        continue
    name = route["name"].removeprefix("api.")
    access = "signed" if auth else "app" if "/oauth/" in path else "public"
    if "webhook" in path:
        access = "uniemr" if "uniemr" in path else "installation"
    for method in route["method"].lower().split("|"):
        if method == "head":
            continue
        key = (
            name + "." + method
            if "GET" in route["method"] and "POST" in route["method"]
            else name
        )
        source = upstream["paths"][path[4:]]
        op = copy.deepcopy(source.get(method) or source["get"])
        op["operationId"] = key
        op["summary"] = titles[key]
        op["security"] = (
            [{k: [] for k in schemes if k != "app"}]
            if auth
            else [{"app": []}, {}]
            if access == "app"
            else []
        )
        params = op.setdefault("parameters", [])
        # Scramble duplicates scalar constraints on the containing list.
        for parameter in params:
            container = parameter["schema"]
            if container.get("type") == "array":
                for attribute in ("format", "enum"):
                    if attribute in container and container[attribute] == container.get(
                        "items", {}
                    ).get(attribute):
                        del container[attribute]
        # Laravel model binding uses public UUIDs even when Scramble infers numeric PKs.
        for p in params:
            if p["in"] == "path" and p["name"] not in ("type", "identifier"):
                p["schema"] = uuid
                p.pop("example", None)
        restricted = set(
            [
                "raw_payload",
                "raw_pos_payload",
                "source_metadata",
                "source_file_path",
                "original_filename",
                "private_notes",
                "review_notes",
                "private_diagnostics",
                "hidden_price",
                "exact_inventory_count",
                "patient",
                "prescriber",
                "license",
                "pos_payload",
            ]
        )
        if "order-selection" in path:
            params[:] = [p for p in params if p["name"] not in restricted]
        if name.endswith((".index", ".search")) and "order-selection" in path:
            for field in ["page", "per_page"]:
                if not any(p["name"] == field for p in params):
                    params.append(param(field, {"type": "integer", "minimum": 1}))
        schema = body(op) if "requestBody" in op else None
        if "dose-resolution" in path or path.endswith("/resolution"):
            if "dose-resolution" in path:
                schema = query_schema(params)
            else:
                schema = copy.deepcopy(body(source["post"]))
            if method == "post":
                params[:] = [p for p in params if p["in"] == "path"]
            else:
                schema = None
        if access == "app":
            fields = (
                ["connection_id"]
                if name.endswith("revoke")
                else ["code", "redirect_uri", "code_verifier", "grant_type"]
            )
            schema = obj(
                {k: string for k in fields + ["client_id", "client_secret"]}, fields
            )
            if "grant_type" in fields:
                schema["properties"]["grant_type"] = {"const": "authorization_code"}
        if access == "installation":
            params[:] = [p for p in params if p["in"] == "path"]
            if method == "get":
                if name.endswith((".index", ".deliveries")):
                    params.append(param("page", {"type": "integer", "minimum": 1}))
            elif method == "delete":
                params.append(param("reason", string))
            else:
                props = schema["properties"]
                props = {
                    k: v
                    for k, v in props.items()
                    if k
                    in [
                        "url",
                        "name",
                        "event_type",
                        "reason",
                        "overlap_minutes",
                        "expected_updated_at",
                        "confirm_destination_change",
                    ]
                }
                props["subscriptions"] = dict(
                    array(string), minItems=1, uniqueItems=True
                )
                required = []
                if name.endswith(".store"):
                    props["external_id"] = string
                    required = ["external_id", "url", "subscriptions"]
                if name.endswith(".subscriptions"):
                    required = ["subscriptions"]
                if name.endswith(".replay"):
                    required = ["reason"]
                schema = obj(props, required)
        if (
            "fulfillment-requests" in path
            and schema
            and not name.endswith("update-evidence")
        ):
            create = name.endswith((".preview", ".store"))
            required = (
                ["source_order_uuid", "type", "items"]
                if create
                else ["expected_version"]
            )
            if name.endswith(".store"):
                required.append("external_request_id")
            if name.endswith(".accept-quote"):
                required.append("quote_id")
            if name.endswith(".reroute"):
                required.append("pharmacy_location_uuid")
            schema["required"] = required
            for field in [
                "custom_quote",
                "action",
                "authorization",
                "decision_reason_code",
            ] + (
                ["expected_version"]
                if create
                else ["source_order_uuid", "type", "items"]
            ):
                schema["properties"].pop(field, None)
        if schema:
            sender_constraints(name, schema)
        # Laravel prohibited fields are emitted as ordinary properties by Scramble.
        if name.startswith("v1.orders."):
            excluded = set(
                "body cda_repository cda_repository_mode content direct_message direct_message_envelope epa_clearinghouse_payload epa_payload fhir_bundle file file_body public_url raw_content raw_fhir_bundle raw_payload source_document_reference storage_key storage_reference url".split()
            )
            params[:] = [p for p in params if p["name"] not in excluded]
            if schema:
                props = schema["properties"]
                if name == "v1.orders.cancel":
                    excluded.update(
                        set(props)
                        - {"reason_code", "reason_text", "reason", "correlation_id"}
                    )
                if name == "v1.orders.amendments.store":
                    excluded.update(("patient", "prescriber", "payload"))
                for field in excluded:
                    props.pop(field, None)
                if name == "v1.orders.store":
                    for collection in ("attachments", "document_references"):
                        for field in excluded:
                            props[collection]["items"]["properties"].pop(field, None)
                if name == "v1.orders.reroute":
                    props["target_pharmacy"]["required"] = [
                        "identifier",
                        "identifier_type",
                    ]
                    schema["anyOf"] = [
                        {"required": ["target_pharmacy"]},
                        {
                            "required": [
                                "target_identifier_type",
                                "target_identifier_value",
                            ]
                        },
                    ]
        idem = name in [
            "v1.orders.store",
            "v1.fulfillment-requests.store",
            "v1.orders.cancel",
            "v1.orders.reroute",
            "v1.erx.messages.store",
        ]
        if idem:
            params.append(
                param("Idempotency-Key", string, "fulfillment" in name, "header")
            )
        if name.endswith("resolution-settings.update"):
            schema["properties"]["default_api_offering_resolution_strategy"][
                "enum"
            ].append(None)
        if schema is not None:
            op["requestBody"] = dict(
                content(schema), required=bool(schema.get("required"))
            )
            if access == "app":
                op["requestBody"]["content"]["application/x-www-form-urlencoded"] = {
                    "schema": schema
                }
        data = response_data(name)
        if name.endswith("offering-catalogs.index"):
            data = array(ref("SenderCatalog"))
        if "offering-entries" in path:
            data = ref("SenderResolution")
        if "dose-resolution" in path:
            data = ref("SenderDose")
        if name == "v1.orders.store":
            data = ref("SenderIntake")
        if name == "v1.auth.test":
            data = obj(
                {
                    "authenticated": {"type": "boolean"},
                    "environment": string,
                    "api_client": {"type": "object"},
                    "scopes": array(string),
                }
            )
        if "resolution-settings" in name:
            data = obj(
                {
                    "default_api_offering_resolution_strategy": {
                        "type": ["string", "null"]
                    },
                    "strategies": array(string),
                    "fallback": string,
                }
            )
        if name == "v1.order-drafts.show":
            data = obj(
                {
                    "order_draft": {"type": "object"},
                    "patient_selection": {"type": ["object", "null"]},
                    "order": {"type": ["object", "null"]},
                }
            )
        if name.startswith("v1.webhook-endpoints.") and not name.endswith(
            (".index", ".test", ".deliveries")
        ):
            data = obj(
                {
                    "endpoint": obj(
                        {
                            "uuid": uuid,
                            "url": string,
                            "status": string,
                            "subscriptions": array(string),
                        }
                    ),
                    "one_time_secret": string,
                }
            )
        assert data is not None or access == "app", name
        if name == "v1.integrations.uniemr.webhook.update":
            data["properties"]["one_time_secret"]["properties"] = {
                "plaintext_once": string, "saved_plaintext_recoverable": {"type": "boolean"}
            }
        success = envelope(data)
        if access == "app":
            success = (
                ref("SenderGrant")
                if name.endswith("token")
                else obj({"revoked": {"type": "boolean"}})
            )
        statuses = [s for s in op["responses"] if s.startswith("2")]
        if name == "v1.orders.store":
            statuses = ["202", "200"]
        if name.endswith(
            (
                "webhook-endpoints.store",
                "fulfillment-requests.store",
                "uniemr.webhook.update",
            )
        ):
            statuses = ["201", "200"]
        if name in ("v1.orders.cancel", "v1.orders.amendments.store"):
            statuses = ["201", "200"]
        if name == "v1.orders.reroute":
            statuses = ["201", "202"]
        if name in ("v1.erx.messages.store", "v1.erx.inbound.store"):
            statuses = ["202", "200"]
        if name == "v1.controlled-substance.attestation-gate.store":
            statuses = ["202"]
        if access == "public":
            statuses = ["201"]
        op["responses"] = {s: response(success) for s in statuses}
        if name.endswith(".evidence"):
            op["responses"]["200"] = {
                "description": "Evidence bytes",
                "content": {
                    m: {"schema": {"type": "string", "format": "binary"}}
                    for m in [
                        "application/pdf",
                        "image/jpeg",
                        "image/png",
                        "image/webp",
                    ]
                },
            }
        op["responses"]["default"] = response(
            ref("OAuthError" if access == "app" else "SenderError"), "Failure"
        )
        meta = {
            "method": method.upper(),
            "path": path,
            "access": access,
            "scope": auth.partition(":")[2] if auth else None,
            "statuses": [int(s) for s in statuses],
            "idempotency": "required"
            if idem and "fulfillment" in name
            else "optional"
            if idem
            else "unspecified",
            "handler": route["action"].split("\\")[-1],
        }
        op["x-sender"] = meta
        manifest[key] = meta
        spec["paths"].setdefault(path, {})[method] = op

while True:
    missing = (
        set(re.findall(r'#/components/schemas/([^"]+)', json.dumps(spec)))
        - schemas.keys()
    )
    if not missing:
        break
    for k in missing:
        schemas[k] = upstream["components"]["schemas"][k]
assert len(manifest) == 73 and len(spec["webhooks"]) == 97
for file, data in [("openapi", spec), ("operations", manifest)]:
    (folder / (file + ".json")).write_text(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )
