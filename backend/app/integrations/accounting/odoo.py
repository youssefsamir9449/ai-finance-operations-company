"""The Odoo adapter: the first real provider (TIS-001 Part 13.2).

Everything here goes through :class:`app.integrations.transport.Transport`. No
socket is opened in this module, and no instance is contacted by the test suite.

What Odoo documents, and what this adapter therefore does:

* Two ways in, both with a per-user API key and no application-level OAuth.
  ``json2`` is the current documented endpoint (``POST /json/2/<model>/<method>``
  with ``Authorization: bearer <key>`` and ``X-Odoo-Database``); ``jsonrpc`` is
  the ``execute_kw`` path every earlier version documents, where the API key is
  used in place of the password. Which one a client's instance answers is a
  property of that instance, so it is configuration, not a guess.
* Keys expire. Odoo's own documentation states that a key cannot be created for
  longer than three months, so a long-lived connection has to be rotated. This
  adapter cannot rotate one: ``refresh_credentials`` is not supported, and it
  says so rather than pretending.
* There is no webhook and no change feed. Synchronization is polling with an
  overlap window, and this module offers no push surface at all.
* There is no third-party bank-feed API. Statement data is read from the models
  the account module owns (``account.bank.statement.line``), which is the
  documented structure, not a feed.
* One Odoo database can hold several companies. A connection that is not scoped to
  one would mix two clients' books in a single read, so the scope is resolved at
  ``connect`` and every read that can span companies carries it.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from app.integrations.accounting.base import AdapterResult
from app.integrations.transport import Response, Transport, TransportError

PROVIDER = "odoo"

#: Odoo cannot refresh a credential, so that operation is deliberately absent.
CAPABILITIES = frozenset(
    {
        "connect",
        "verify_connection",
        "get_company_profile",
        "get_chart_of_accounts",
        "get_suppliers",
        "get_customers",
        "get_transactions",
        "get_bank_transactions",
        "create_draft_journal",
        "get_transaction_status",
    }
)

API_STYLES = ("json2", "jsonrpc")


class OdooError(RuntimeError):
    """A call Odoo answered with an error, or did not answer at all."""


class OdooAdapter:
    """One connection to one Odoo database, through one transport."""

    external_system = PROVIDER
    capabilities = CAPABILITIES

    def __init__(
        self,
        transport: Transport,
        *,
        base_url: str,
        database: str,
        api_key: str,
        api_style: str = "json2",
        login: str | None = None,
        company_id: int | None = None,
        page_size: int = 200,
        max_pages: int = 50,
    ) -> None:
        if api_style not in API_STYLES:
            raise ValueError(f"unknown Odoo API style: {api_style}")
        if api_style == "jsonrpc" and not login:
            raise ValueError("the jsonrpc style authenticates as a user: login is required")
        self._transport = transport
        self._base = base_url.rstrip("/")
        self._database = database
        self._api_key = api_key
        self._api_style = api_style
        self._login = login
        self._company_id = company_id
        self._page_size = page_size
        self._max_pages = max_pages
        self._uid: int | None = None

    # -- transport plumbing -------------------------------------------------
    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._api_style == "json2":
            headers["Authorization"] = f"bearer {self._api_key}"
            headers["X-Odoo-Database"] = self._database
        return headers

    def _post(self, path: str, body: Mapping[str, Any]) -> Any:
        """One request. Returns the JSON payload or raises :class:`OdooError`."""
        url = f"{self._base}{path}"
        try:
            response: Response = self._transport.request(
                "POST", url, headers=self._headers(), json=dict(body)
            )
        except TransportError as exc:  # no response at all
            raise OdooError(f"{url} did not answer: {exc}") from exc

        if not response.ok:
            raise OdooError(f"HTTP {response.status_code} from {url}: {_message(response.body)}")

        payload = response.body
        # Odoo answers a JSON-RPC failure with HTTP 200 and an error envelope.
        # Treating that as success is how a sync reports "nothing changed".
        if isinstance(payload, Mapping) and payload.get("error"):
            raise OdooError(f"Odoo error from {url}: {_message(payload['error'])}")
        if isinstance(payload, Mapping) and "result" in payload:
            return payload["result"]
        return payload

    def _execute(
        self, model: str, method: str, args: Sequence[Any], kwargs: Mapping[str, Any]
    ) -> Any:
        if self._api_style == "json2":
            return self._post(f"/json/2/{model}/{method}", kwargs)
        if self._uid is None:
            self._authenticate()
        body = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [self._database, self._uid, self._api_key, model, method, list(args), dict(kwargs)],
            },
        }
        return self._post("/jsonrpc", body)

    def _authenticate(self) -> int:
        if self._api_style != "jsonrpc":
            raise OdooError("the json2 style does not authenticate with a login")
        body = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "common",
                "method": "login",
                "args": [self._database, self._login, self._api_key],
            },
        }
        uid = self._post("/jsonrpc", body)
        if not isinstance(uid, int) or uid <= 0:
            raise OdooError("Odoo refused the login: no user id returned")
        self._uid = uid
        return uid

    def _read(self, model: str, ids: Sequence[int], fields: Sequence[str]) -> Any:
        """Read named fields of named records.

        The two styles disagree about where the ids go: JSON-2 carries them in the
        body as ``ids``, while ``execute_kw`` takes the recordset as the first
        positional argument. Getting this wrong is a silent empty read, so it is
        written once here.
        """
        if self._api_style == "json2":
            return self._post(f"/json/2/{model}/read", {"ids": list(ids), "fields": list(fields)})
        return self._execute(model, "read", [list(ids)], {"fields": list(fields)})

    def _search_read(
        self,
        model: str,
        *,
        domain: Sequence[Any],
        fields: Sequence[str],
        order: str | None = None,
    ) -> list[dict[str, Any]]:
        """Every matching record, or an error. Never a silently truncated page."""
        records: list[dict[str, Any]] = []
        offset = 0
        for _ in range(self._max_pages):
            kwargs: dict[str, Any] = {
                "domain": list(domain),
                "fields": list(fields),
                "limit": self._page_size,
                "offset": offset,
            }
            if order:
                kwargs["order"] = order
            page = self._execute(model, "search_read", [], kwargs)
            if not isinstance(page, list):
                raise OdooError(f"{model}.search_read returned {type(page).__name__}, not a list")
            records.extend(page)
            if len(page) < self._page_size:
                return records
            offset += self._page_size
        raise OdooError(
            f"{model}: more than {self._max_pages * self._page_size} records matched; "
            "narrow the window rather than trusting a partial page"
        )

    def _result(self, payload: Any, *, external_record_id: str | None = None) -> AdapterResult:
        return AdapterResult(
            external_system=PROVIDER,
            execution_status="succeeded",
            external_record_id=external_record_id,
            payload=payload,
        )

    def _failure(self, error: Exception) -> AdapterResult:
        return AdapterResult(
            external_system=PROVIDER,
            execution_status="failed",
            error=str(error),
        )

    # -- Part 13.2 operations ----------------------------------------------
    def connect(self, **kwargs: Any) -> AdapterResult:
        """Establish what the connection is, and which company it may read.

        A database with exactly one company adopts it. A database with several
        refuses to guess: an unscoped connection would read two companies' books
        as if they were one client's.
        """
        try:
            if self._api_style == "jsonrpc":
                self._authenticate()
            companies = self._search_read(
                "res.company", domain=[], fields=["id", "name", "currency_id"], order="id"
            )
            if not companies:
                raise OdooError("the database returned no company record")
            available = {row["id"]: row.get("name") for row in companies}
            if self._company_id is None:
                if len(available) != 1:
                    raise OdooError(
                        "this database holds "
                        f"{len(available)} companies "
                        f"({', '.join(f'{cid}: {name}' for cid, name in available.items())}); "
                        "a connection must be scoped to one company before it reads anything"
                    )
                self._company_id = next(iter(available))
            elif self._company_id not in available:
                raise OdooError(
                    f"company {self._company_id} is not in this database; "
                    f"available: {', '.join(str(cid) for cid in available)}"
                )
            return self._result(
                {
                    "database": self._database,
                    "api_style": self._api_style,
                    "uid": self._uid,
                    "company_id": self._company_id,
                    "company_name": available[self._company_id],
                }
            )
        except OdooError as exc:
            return self._failure(exc)

    def _scoped(self) -> int:
        """The company this connection may read. Refusing beats reading everything."""
        if self._company_id is None:
            raise OdooError(
                "this connection is not scoped to a company: call connect() so one is "
                "resolved, or configure company_id for a database that holds several"
            )
        return self._company_id

    def verify_connection(self) -> AdapterResult:
        """Which companies this credential can see, and which one is in scope."""
        try:
            domain: list[Any] = []
            if self._company_id is not None:
                domain = [["id", "=", self._company_id]]
            companies = self._search_read(
                "res.company", domain=domain, fields=["id", "name", "currency_id"], order="id"
            )
            if not companies:
                return self._failure(OdooError("the database returned no company record"))
            return self._result({"companies": companies, "scoped_to": self._company_id})
        except OdooError as exc:
            return self._failure(exc)

    def get_company_profile(self) -> AdapterResult:
        try:
            companies = self._search_read(
                "res.company",
                domain=[["id", "=", self._scoped()]],
                fields=["id", "name", "currency_id", "country_id", "vat", "email", "phone"],
                order="id",
            )
            return self._result(companies)
        except OdooError as exc:
            return self._failure(exc)

    def get_chart_of_accounts(self) -> AdapterResult:
        try:
            accounts = self._search_read(
                "account.account",
                domain=[["company_ids", "in", [self._scoped()]], ["deprecated", "=", False]],
                fields=["id", "code", "name", "account_type", "reconcile"],
                order="code",
            )
            return self._result(accounts)
        except OdooError as exc:
            return self._failure(exc)

    def get_suppliers(self) -> AdapterResult:
        return self._partners("supplier_rank")

    def get_customers(self) -> AdapterResult:
        return self._partners("customer_rank")

    def _partners(self, rank_field: str) -> AdapterResult:
        try:
            partners = self._search_read(
                "res.partner",
                domain=[
                    "|",
                    ["company_id", "=", False],
                    ["company_id", "=", self._scoped()],
                    [rank_field, ">", 0],
                ],
                fields=["id", "name", "vat", "email", "phone", rank_field, "active"],
                order="id",
            )
            return self._result(partners)
        except OdooError as exc:
            return self._failure(exc)

    def get_transactions(self, **kwargs: Any) -> AdapterResult:
        """Posted and draft moves, filtered by date when a window is given."""
        try:
            domain: list[Any] = [["company_id", "=", self._scoped()]]
            if kwargs.get("date_from"):
                domain.append(["date", ">=", str(kwargs["date_from"])])
            if kwargs.get("date_to"):
                domain.append(["date", "<=", str(kwargs["date_to"])])
            if kwargs.get("move_type"):
                domain.append(["move_type", "=", str(kwargs["move_type"])])
            moves = self._search_read(
                "account.move",
                domain=domain,
                fields=[
                    "id",
                    "name",
                    "move_type",
                    "state",
                    "date",
                    "invoice_date",
                    "amount_total",
                    "currency_id",
                    "partner_id",
                    "ref",
                ],
                order="id desc",
            )
            return self._result(moves)
        except OdooError as exc:
            return self._failure(exc)

    def get_bank_transactions(self, **kwargs: Any) -> AdapterResult:
        """Statement lines as Odoo stores them, with their reconciliation state."""
        try:
            domain: list[Any] = [["company_id", "=", self._scoped()]]
            if kwargs.get("date_from"):
                domain.append(["date", ">=", str(kwargs["date_from"])])
            if kwargs.get("date_to"):
                domain.append(["date", "<=", str(kwargs["date_to"])])
            lines = self._search_read(
                "account.bank.statement.line",
                domain=domain,
                fields=[
                    "id",
                    "date",
                    "payment_ref",
                    "amount",
                    "currency_id",
                    "journal_id",
                    "statement_id",
                    "is_reconciled",
                ],
                order="date desc, id desc",
            )
            return self._result(lines)
        except OdooError as exc:
            return self._failure(exc)

    def create_draft_journal(self, **kwargs: Any) -> AdapterResult:
        """Create a journal entry and leave it in draft.

        Two things this refuses to do: post the entry (no ``action_post`` is ever
        called), and create a duplicate when the same idempotency reference is
        already in the books. The reference is written to Odoo's own ``ref``
        field, so the guard is visible to the client's accountants too.
        """
        vals = dict(kwargs.get("journal") or {})
        if not vals.get("line_ids"):
            return self._failure(ValueError("a journal entry needs at least one line"))
        idempotency_key = kwargs.get("idempotency_key")
        try:
            if idempotency_key:
                existing = self._execute(
                    "account.move",
                    "search_read",
                    [],
                    {
                        "domain": [["ref", "=", str(idempotency_key)]],
                        "fields": ["id", "name", "state", "ref"],
                        "limit": 1,
                    },
                )
                if existing:
                    return self._result(
                        {"reused": True, "move": existing[0]},
                        external_record_id=str(existing[0]["id"]),
                    )

            company = self._scoped()
            if vals.get("company_id") not in (None, company):
                raise OdooError(
                    f"refusing to write into company {vals['company_id']}: this connection is "
                    f"scoped to company {company}"
                )
            vals["company_id"] = company
            vals.setdefault("move_type", "entry")
            if idempotency_key:
                vals["ref"] = str(idempotency_key)
            created = self._execute("account.move", "create", [], {"vals_list": [vals]})
            move_id = _first_id(created)
            if move_id is None:
                raise OdooError("Odoo created no record and returned no id")

            state = self._read("account.move", [move_id], ["id", "name", "state"])
            current = state[0] if isinstance(state, list) and state else {}
            if current.get("state") != "draft":
                return self._failure(
                    OdooError(
                        f"journal entry {move_id} is in state {current.get('state')!r}, not draft"
                    )
                )
            return self._result({"reused": False, "move": current}, external_record_id=str(move_id))
        except OdooError as exc:
            return self._failure(exc)

    def get_transaction_status(self, external_record_id: str) -> AdapterResult:
        try:
            move_id = int(external_record_id)
        except (TypeError, ValueError):
            return self._failure(ValueError(f"not an Odoo record id: {external_record_id!r}"))
        try:
            rows = self._read(
                "account.move",
                [move_id],
                ["id", "name", "state", "amount_total", "company_id"],
            )
            if not rows:
                return self._failure(OdooError(f"no journal entry with id {move_id}"))
            row_company = rows[0].get("company_id")
            row_company_id = row_company[0] if isinstance(row_company, (list, tuple)) else row_company
            if row_company_id is not None and row_company_id != self._scoped():
                return self._failure(
                    OdooError(
                        f"journal entry {move_id} belongs to company {row_company_id}, not to "
                        f"the company this connection is scoped to ({self._scoped()})"
                    )
                )
            return self._result(rows[0], external_record_id=str(move_id))
        except OdooError as exc:
            return self._failure(exc)

    def refresh_credentials(self) -> AdapterResult:
        """Not supported: Odoo API keys are created and revoked, never refreshed."""
        return AdapterResult(
            external_system=PROVIDER,
            execution_status="not_supported",
            error=(
                "odoo does not support refresh_credentials: an API key is created with an "
                "expiry of at most three months and revoked, so a connection is re-keyed "
                "rather than refreshed"
            ),
        )


def _first_id(created: Any) -> int | None:
    if isinstance(created, int):
        return created
    if isinstance(created, list) and created:
        first = created[0]
        if isinstance(first, int):
            return first
        if isinstance(first, Mapping) and isinstance(first.get("id"), int):
            return first["id"]
    return None


def _message(body: Any) -> str:
    """A short, readable reason out of whatever the provider answered."""
    if isinstance(body, Mapping):
        data = body.get("data") if isinstance(body.get("data"), Mapping) else body
        for key in ("message", "error", "name"):
            value = data.get(key) if isinstance(data, Mapping) else None
            if value:
                return str(value)[:300]
        return str(dict(list(body.items())[:3]))[:300]
    return str(body)[:300]
