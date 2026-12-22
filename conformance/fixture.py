"""Synthetic scenario data only. No outbound calls or clinical calculations."""

import copy
import json

from .common import OPS, SPEC, challenge, sha, uid

SCOPES = sorted({o["scope"] for o in OPS.values() if o["scope"]})
DEFAULT = "default_api_offering_resolution_strategy"


class Failure(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code
        super().__init__(code)


class Fixture:
    def __init__(self):
        self.calls = []
        self.nonces = set()
        self.keys = {
            "direct": "fixture-direct",
            "installation": "fixture-installation",
            "limited": "fixture-limited",
            "uniemr": "fixture-uniemr",
        }
        self.codes = {
            "demo-code": (challenge("a" * 48), "https://client.example.test/callback")
        }
        self.used = {}
        self.idem = {}
        self.default = None
        self.orders = {}
        self.draft = None
        self.endpoints = {}
        self.deliveries = []
        self.resources = {}
        self.invitations = 0
        self.version = 1
        self.fulfillment = "pending"
        self.revoked = False
        self.scopes = SCOPES
        self.connection = uid()
        self.grant = None

    def select(self):
        if not self.draft or self.draft["order"]:
            raise Failure(409, "no_pending_selection")
        order = {
            "uuid": uid(),
            "external_order_id": self.draft["order_draft"]["external_order_id"],
            "status": "submitted",
        }
        self.orders[uid()] = order
        self.draft.update(order=order, patient_selection={"status": "submitted"})
        self.draft["order_draft"]["status"] = "submitted"

    def apply(self, key, values, headers):
        k = key.removeprefix("v1.")
        status = OPS[key]["statuses"][0]
        if k == "oauth.token":
            code = values["code"]
            if code in self.used:
                self.keys.pop(self.used[code], None)
                raise Failure(400, "invalid_grant")
            if self.codes.get(code) != (
                challenge(values["code_verifier"]),
                values["redirect_uri"],
            ):
                raise Failure(400, "invalid_grant")
            del self.codes[code]
            self.used[code] = "installation"
            self.revoked = False
            self.keys["installation"] = "fixture-installation"
            return 200, dict(
                token_type="uniscript_hmac",
                key_identifier="installation",
                secret=self.keys["installation"],
                environment="sandbox",
                scope=" ".join(self.scopes),
                organization=dict(id=uid(), name="Fixture clinic"),
                signing=dict(
                    algorithm="hmac-sha256", key_derivation="sha256_plaintext_secret"
                ),
                installation_id=uid(2),
                installation_uuid=uid(3),
                connection_id=self.connection,
                medication_mode="standard",
            )
        if k == "oauth.revoke":
            if values["connection_id"] == self.connection:
                self.keys.pop("installation", None)
                self.revoked = True
            return 200, {"revoked": True}
        meta = {"request_id": uid(len(self.calls) + 1)}
        idem = headers.get("Idempotency-Key")
        fingerprint = sha(json.dumps(values, sort_keys=True).encode())
        identity = (headers.get("X-Uniscript-Key"), key, idem)
        if idem and identity in self.idem:
            old, reply = self.idem[identity]
            if old != fingerprint:
                raise Failure(409, "duplicate_resource")
            result = copy.deepcopy(reply)
            result["meta"]["idempotency"] = {"replayed": True}
            return (202 if k == "orders.store" else 200), result
        data = self.data(k, values, meta, headers)
        if isinstance(data, bytes):
            return status, data
        reply = {"data": data, "meta": meta}
        if idem:
            meta["idempotency"] = {"replayed": False}
            self.idem[identity] = (fingerprint, copy.deepcopy(reply))
        return status, reply

    def data(self, k, v, meta, h):
        u = uid()
        if k == "auth.test":
            return dict(
                authenticated=True,
                environment="sandbox",
                api_client={"uuid": u, "key_identifier": h["X-Uniscript-Key"]},
                scopes=self.scopes,
            )
        if k == "sender-registrations.store":
            meta["invitation_id"] = 1
            return dict(uuid=u, status="pending")
        if "resolution-settings" in k:
            if DEFAULT in v:
                self.default = v[DEFAULT]
            return {
                DEFAULT: self.default,
                "strategies": ["priority", "lowest_price", "patient_selects"],
                "fallback": "entry_then_catalog",
            }
        if "offering-catalogs" in k:
            entry = dict(uuid=u, drug_concept_uuid=u)
            if v.get("include_dose_fulfillment") in ("1", "true", True):
                entry["dose_fulfillment"] = {
                    "orderable_doses": [
                        {"dose_variation_uuid": u, "fulfilling_option_count": 2}
                    ]
                }
            return self.page(
                [
                    dict(uuid=u, name="Sample catalog", entries=[entry]),
                    dict(uuid=uid(2), name="Backup catalog", entries=[]),
                ],
                v,
                meta,
            )
        if "resolution.show." in k:
            return self.resolve(k, v)
        if k == "orders.store":
            ext = v["external_order_id"]
            if any(x["external_order_id"] == ext for x in self.orders.values()) or (
                self.draft and self.draft["order_draft"]["external_order_id"] == ext
            ):
                raise Failure(409, "duplicate_resource")
            if v.get("offering_resolution_strategy", self.default) == "patient_selects":
                self.invitations += 1
                self.draft = {
                    "order_draft": dict(uuid=u, status="draft", external_order_id=ext),
                    "patient_selection": dict(status="pending", invitation_sent=True),
                    "order": None,
                }
                return dict(
                    status="awaiting_patient_selection",
                    order_uuid=None,
                    external_order_id=ext,
                    order_draft=self.draft["order_draft"],
                    patient_selection=self.draft["patient_selection"],
                )
            identifier = uid(len(self.orders) + 1)
            self.orders[identifier] = dict(
                uuid=identifier, status="submitted", external_order_id=ext
            )
            return dict(
                order_uuid=identifier, status="submitted", external_order_id=ext
            )
        if k.startswith("order-drafts."):
            draft = self.draft or dict(
                order_draft=dict(uuid=u, external_order_id="demo-001", status="draft"),
                order=None,
                patient_selection={"status": "pending"},
            )
            if k.endswith("index"):
                return (
                    [draft["order_draft"]]
                    if draft["order_draft"]["external_order_id"]
                    == v.get("external_order_id")
                    else []
                )
            return draft
        if k.startswith("orders."):
            if k == "orders.index":
                return self.page(
                    [dict(x, order_uuid=x["uuid"]) for x in self.orders.values()],
                    v,
                    meta,
                )
            order = self.orders.setdefault(
                v["order"],
                dict(uuid=v["order"], status="submitted", external_order_id="demo-001"),
            )
            if k == "orders.show":
                return dict(order, order_uuid=order["uuid"])
            if k == "orders.cancel":
                if order["status"] == "cancelled":
                    raise Failure(409, "invalid_transition")
                order["status"] = "cancelled"
                return dict(
                    order_uuid=order["uuid"],
                    order_status="cancelled",
                    cancellation_request_uuid=u,
                    duplicate=False,
                )
            if k == "orders.fulfillment-eligibility":
                return {"eligible": order["status"] != "cancelled"}
            if k == "orders.fulfillment":
                return {"order_uuid": order["uuid"], "shipments": []}
            if k.endswith("schedule.update"):
                return dict(
                    revision=v["expected_revision"] + 1, starts_on=v["starts_on"]
                )
            group = k.split(".")[1]
            items = self.resources.setdefault(
                "reroutes" if group == "reroute" else group, []
            )
            if k.endswith(".index"):
                return items
            row = dict(uuid=u, status="active")
            if k.endswith((".expire", ".expire-access", ".destroy")):
                row["status"] = "removed" if k.endswith(".destroy") else "expired"
            if group == "attachments":
                row.update(order_uuid=v["order"], restricted={"attachment_private_content": True})
            if group == "amendments":
                row.update(amendment_uuid=u, order_uuid=v["order"])
            if group == "reroute":
                items.append(
                    dict(
                        order_uuid=v["order"],
                        reroute_request_uuid=u,
                        reroute_status="applied",
                    )
                )
                return dict(applied=True, allowed=True, reroute_request=items[-1])
            items[:] = [row]
            return row
        if k.startswith("fulfillment-requests."):
            if k.endswith(".evidence"):
                return b"%PDF-1.4\n%Synthetic fixture\n%%EOF\n"
            if k.endswith(".preview"):
                return dict(
                    options=[{"pharmacy_location_uuid": u, "quote_id": "a" * 64}],
                    blocker=None,
                    patient_version=1,
                )
            if "expected_version" in v:
                if self.version != v["expected_version"]:
                    raise Failure(409, "stale_version")
                self.version += 1
                self.fulfillment = {
                    "cancel": "cancelled",
                    "accept-quote": "accepted",
                    "reroute": "rerouted",
                }.get(k.split(".")[-1], self.fulfillment)
            row = dict(uuid=u, status=self.fulfillment, version=self.version)
            return [row] if k.endswith(".index") else row
        if k.startswith("webhook"):
            return self.webhook(k, v)
        if k.startswith("integrations."):
            return dict(
                endpoint={"uuid": u, "url": v["url"]},
                one_time_secret=dict(plaintext_once="fixture-hook", saved_plaintext_recoverable=False),
            )
        if k.startswith("controlled-"):
            return dict(
                accepted=True,
                domain_processing_deferred=True,
                envelope={},
                pdmp_metadata={},
            )
        if k.startswith(("erx.inbound", "erx.messages", "erx.transactions")):
            if k == "erx.inbound.store":
                return dict(message_uuid=u, validation_status="accepted")
            record = dict(
                message_uuid=u, standard={"standard_key": "ncpdp_script"},
                references={"transaction_uuid": u},
                status={"validation": "accepted", "processing": "mapped_to_order"},
            )
            if k == "erx.transactions.show":
                record.update(transaction_uuid=u, status={"current_state": "mapped_to_order"})
            return record
        row = {
            "uuid": u,
            "name": "Fixture pharmacy" if "pharmac" in k else "Fixture item",
        }
        if k in ("pharmacies.index", "pharmacies.show"):
            row = dict(
                location_uuid=u, organization_uuid=u, display_name="Fixture pharmacy"
            )
        if k == "pharmacies.capabilities.index":
            return [dict(capability_type="delivery", label="Delivery")]
        if k.endswith("capabilities.show"):
            return dict(pharmacy_uuid=u, capabilities=[])
        if k.endswith("routing-profile.show"):
            return dict(pharmacy_uuid=u, routing_profile={})
        if k.endswith("availability.index"):
            return [dict(uuid=u, status="available")]
        if k.endswith("fulfillment-options.index"):
            row = dict(
                type="fulfillment_option",
                option=dict(uuid=u, orderable=True, reason_codes=[]),
            )
        if k.endswith((".index", ".search")):
            return self.page([row], v, meta)
        if k == "pharmacies.show":
            return row
        raise RuntimeError(k)

    def page(self, rows, v, meta):
        page, size = int(v.get("page", 1)), int(v.get("per_page", 20))
        if min(page, size) < 1:
            raise Failure(422, "validation_error")
        meta["pagination"] = dict(
            current_page=page,
            per_page=size,
            total=len(rows),
            last_page=max(1, (len(rows) + size - 1) // size),
        )
        return rows[(page - 1) * size : page * size]

    def resolve(self, k, v):
        strategy = v.get("offering_resolution_strategy") or self.default or "priority"
        dose = "dose-resolution" in k
        if bool(v.get("dose_amount")) != bool(v.get("dose_unit")):
            raise Failure(422, "dose_identity_required")
        if v.get("dose_amount") or v.get("dose_variation_uuid"):
            if not v.get("frequency") or not v.get("days_supply"):
                raise Failure(422, "dose_terms_required")
        if float(v.get("quantity", 1)) <= 0:
            raise Failure(422, "invalid_quantity")
        options = [
            dict(
                option_uuid=uid(i),
                pharmacy_location_uuid=uid(i),
                eligible=True,
                offering_option_uuid=uid(i),
                location={"uuid": uid(i), "display_name": "Fixture pharmacy " + str(i)},
                pricing={
                    "course_total" if dose else "total": price,
                    "currency": "USD",
                    "shipping_amount": None,
                    "shipping_included": False,
                },
                tier=i,
            )
            for i, price in [(1, "24.5000"), (2, "19.9000")]
        ]
        if dose:
            custom = v.get("dose_amount") not in (None, "2.5")
            missing = not (v.get("dose_variation_uuid") or v.get("dose_amount"))
            return dict(
                dose_variations=[{"uuid": uid(), "amount": "2.5", "unit": "mg"}],
                custom_dose=custom,
                dose_variation=None if custom or missing else {"uuid": uid()},
                options=[] if missing else options,
                blockers=["dose.variation_required"] if missing else [],
            )
        selected = {
            "priority": uid(),
            "lowest_price": uid(2),
            "patient_selects": None,
            "sender_selects": v.get("offering_option_uuid")
            or v.get("offering_pharmacy_location_uuid"),
        }.get(strategy)
        if selected and selected not in (uid(), uid(2)):
            raise Failure(422, "invalid_option")
        return dict(
            entry={"uuid": v["entry"]},
            catalog={"uuid": uid()},
            requested_quantity=str(v.get("quantity", 1)),
            candidates=options,
            resolution_strategy=strategy,
            selected_option_uuid=selected,
            selected_option=next(
                (x for x in options if x["option_uuid"] == selected), None
            ),
        )

    def webhook(self, k, v):
        if k == "webhook-events.index":
            return [{"event_type": x} for x in SPEC["webhooks"]]
        if k == "webhook-endpoints.index":
            return list(self.endpoints.values())
        if k.endswith(".deliveries"):
            return self.deliveries
        if k.endswith((".test", ".replay")):
            delivery = dict(
                uuid=uid(len(self.deliveries) + 1),
                status="queued",
                event_type="webhook.test",
            )
            self.deliveries.append(delivery)
            return delivery
        endpoint = self.endpoints.get(uid())
        if k.endswith(".store") and endpoint:
            if any(
                endpoint.get(f) != v.get(f)
                for f in ("external_id", "url", "subscriptions")
            ):
                raise Failure(409, "duplicate_resource")
            return {"endpoint": endpoint}
        if endpoint is None:
            if self.resources.get("deleted"):
                raise Failure(404, "not_found")
            endpoint = dict(
                uuid=uid(),
                status="active",
                subscriptions=[],
                url="https://receiver.example.test/hooks",
                secret_version=0,
            )
            self.endpoints[uid()] = endpoint
        if k.endswith((".store", ".update", ".subscriptions")):
            endpoint.update(v)
        if k.endswith(".disable"):
            endpoint["status"] = "disabled"
        if k.endswith(".enable"):
            endpoint["status"] = "active"
        if k.endswith(".destroy"):
            self.endpoints.clear()
            self.resources["deleted"] = True
            endpoint["status"] = "deleted"
        result = {"endpoint": endpoint}
        if k.endswith((".store", ".rotate-secret")):
            endpoint["secret_version"] += 1
            result["one_time_secret"] = "fixture-hook-" + str(
                endpoint["secret_version"]
            )
        return result
