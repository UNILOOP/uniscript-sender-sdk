import base64
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit

from ._resources import Resources
from .http import Transport, UniscriptError


class ConsentError(UniscriptError):
    """Invalid, expired, denied or previously consumed callback."""


@dataclass(repr=False)
class Authorization:
    url: str
    state: str
    verifier: str
    redirect_uri: str
    expires_at: float
    consumed: bool = False

    def exchange_payload(self, callback):
        state = callback.get("state")
        if self.consumed or time.time() >= self.expires_at:
            raise ConsentError("Expired or consumed authorization")
        if not isinstance(state, str) or not hmac.compare_digest(self.state.encode(), state.encode()):
            raise ConsentError("Invalid OAuth state")
        self.consumed = True
        if "error" in callback or not callback.get("code"):
            raise ConsentError("Consent denied or missing code")
        return dict(grant_type="authorization_code", code=callback["code"],
                    code_verifier=self.verifier, redirect_uri=self.redirect_uri)


class Client(Resources):
    """Use a separate client per sender, environment and installation."""

    def __init__(self, origin: str | None = None, *, key_identifier=None, secret=None, environment="sandbox",
                 client_id=None, client_secret=None, timeout=15, read_retries=0):
        self._http = Transport(origin, key_identifier=key_identifier, secret=secret,
                               environment=environment, client_id=client_id,
                               client_secret=client_secret, timeout=timeout,
                               read_retries=read_retries)
        super().__init__(self._http)

    def authorize(self, redirect_uri: str, scopes: list[str], *, installation_id=None,
                  medication_mode=None, organization_hint=None, ttl=300) -> Authorization:
        """Save the result server-side, bound to the initiating browser session."""
        if not self._http.client_id or not redirect_uri or ttl <= 0:
            raise ValueError("Set client_id, redirect_uri and a positive lifetime")
        if not " ".join(scopes).strip():
            raise ValueError("Select at least one scope")
        if medication_mode not in (None, "standard", "otc_only"):
            raise ValueError("Invalid medication mode")
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        state = secrets.token_urlsafe(32)
        params = dict(response_type="code", client_id=self._http.client_id,
                      environment=self._http.environment, redirect_uri=redirect_uri,
                      scope=" ".join(scopes), state=state, code_challenge_method="S256",
                      code_challenge=challenge.decode().rstrip("="))
        if installation_id:
            params["installation_id"] = installation_id
        if organization_hint:
            params["organization_hint"] = organization_hint
        if medication_mode:
            params["medication_mode"] = medication_mode
        url = self._http.origin + "/oauth/authorize?" + urlencode(params)
        return Authorization(url, state, verifier, redirect_uri, time.time() + ttl)

    def exchange(self, authorization: Authorization, callback: dict):
        return self.oauth.token(body=authorization.exchange_payload(callback))

    def for_grant(self, grant: dict):
        if grant.get("token_type") != "uniscript_hmac" or grant["environment"] != self._http.environment:
            raise ValueError("Unexpected grant type or environment")
        return Client(self._http.origin, key_identifier=grant["key_identifier"],
                      secret=grant["secret"], environment=grant["environment"],
                      timeout=self._http.timeout, read_retries=self._http.read_retries)

    def track_order(self, submission, *, max_polls=5, interval=2):
        """Retrieve an order, polling a held draft without resubmitting."""
        order = submission.data.get("order_uuid")
        if order:
            return self.orders.retrieve(order)
        draft = submission.data["order_draft"]["uuid"]
        for attempt in range(max_polls):
            if attempt:
                time.sleep(interval)
            result = self.order_drafts.retrieve(draft)
            order = (result.data.get("order") or {}).get("uuid")
            if order:
                return self.orders.retrieve(order)
        raise TimeoutError("Order draft still pending")


def pages(fetch, *args, query=None):
    """Yield envelopes, preserving filters and ignoring link hosts."""
    params = dict(query or {})
    seen = set()
    while True:
        position = (str(params.get("page", 1)), str(params.get("before")))
        if position in seen:
            raise UniscriptError("Repeated pagination cursor")
        seen.add(position)
        response = fetch(*args, query=dict(params))
        yield response
        meta = response.meta
        if "next_before" in meta:
            if not meta["next_before"]:
                return
            params["before"] = meta["next_before"]
            continue
        info = meta.get("pagination") or {}
        current = int(info.get("current_page", params.get("page", 1)))
        if current < int(info.get("last_page", current)):
            params["page"] = current + 1
            continue
        link = (response.body.get("links") or meta.get("links") or info.get("links") or {}).get("next")
        if not link:
            return
        values = parse_qs(urlsplit(link).query)
        if "before" in values:
            params["before"] = values["before"][0]
        elif "page" in values:
            params["page"] = int(values["page"][0])
        else:
            return


def dose_terms(drug_concept_uuid, frequency, days_supply, *, dose_variation_uuid=None,
               dose_amount=None, dose_unit=None, **options):
    """Build a resolution request. Order intake uses medications[].dose instead."""
    terms = dict(drug_concept_uuid=drug_concept_uuid, frequency=frequency,
                 days_supply=days_supply, **options)
    if dose_variation_uuid and dose_amount is None and dose_unit is None:
        return dict(terms, dose_variation_uuid=dose_variation_uuid)
    if not dose_variation_uuid and dose_amount is not None and dose_unit:
        return dict(terms, dose_amount=str(dose_amount), dose_unit=dose_unit)
    raise ValueError("Supply a variation or a dose amount and unit")


def quantity_terms(quantity, unit, **options):
    return dict(quantity=quantity, unit=unit, **options)


def build_order(external_order_id, *, patient, prescriber, medications, **fields):
    if not external_order_id or not medications:
        raise ValueError("Supply a stable external order ID and medications")
    return dict(external_order_id=external_order_id, patient=patient, prescriber=prescriber,
                medications=medications, **fields)
