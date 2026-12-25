# AGENTS.md

Guidance for coding agents working in this repository.

## Project overview

**finautapi-client** is a Python client library for the FinAut API
(Norwegian authorization schemes for financial advisers, served from
`api.norsktest.no`). It wraps users, companies, departments, user status,
exam results, competency results and employment records, with OAuth2
client-credentials auth.

- Runtime dependencies: only `requests` and `python-dateutil`.
- Type hints throughout.
- Not a Django app, and it does not depend on other /srv packages.

## Architecture

**Client** (`finautapi_client/client.py`)
- `FinAutAPIClient(client_id, client_secret, host=None, timeout=30,
  verify_ssl=True, debug=False)` is the entry point and creates every
  resource (`client.users`, `client.companies`, `client.departments`,
  `client.userstatus`, `client.results`, `client.competency_results`,
  `client.employment`).
- Base URL `{host}/finautapi/v1/`, token URL `{host}/o/token/`; host
  defaults to `https://api.norsktest.no`.
- `request()` builds the URL with `urljoin()`, gets a token from
  `OAuth2Handler.access_token`, sends the request, then
  `_handle_response_errors()` raises on 4xx/5xx.
- `get_all()` follows pages (`{"count", "next", "results"}`, 100 per page)
  and also accepts a plain-list response.
- `extract_id_from_url()` pulls the numeric id out of an API URL.

**Auth** (`finautapi_client/auth.py`)
- `OAuth2Handler`: `grant_type=client_credentials`, scope `read write`;
  refreshes 60 s before expiry (`_refresh_buffer`).
- On a 401 the client calls `auth.invalidate_token()` and raises; there is
  no automatic retry, the next call fetches a fresh token.
- `BasicAuthHandler` is for development only; the client does not use it.

**Resources** (`finautapi_client/resources/`): one class per endpoint group,
calling the client's `get/post/put/patch/delete`. Filters differ per
resource; read the class.

**Exceptions** (`finautapi_client/exceptions.py`): base
`FinAutAPIException` (with `response` and `status_code`);
`AuthenticationError` 401, `PermissionDeniedError` 403, `NotFoundError`
404, `ValidationError` 422, `RateLimitError` 429, `ServerError` 5xx. Any
other status, including 400, raises the base class.

**Webhooks** (`finautapi_client/webhooks.py`): `verify_signature()` checks
the `X-FinAut-Signature` header (sha256 HMAC of the raw body), present when
Norsk Test has set a secret on the webhook. Verify before parsing.

`persnr.py` has helpers for Norwegian personal numbers.

## Development

```bash
pip install -e ".[dev]"                 # pytest, pytest-cov, responses, black, flake8
pip install -r requirements-dev.txt     # also pylint, mypy, sphinx
pytest
pytest --cov=finautapi_client
pytest tests/test_client.py -k name
flake8 finautapi_client
mypy finautapi_client
```

Do not run `black`: /srv has no auto-formatters (see the /srv style guide).

Tests mock HTTP with `responses` (`@responses.activate`, then register the
mock responses).

### Examples

`examples/01_...` to `07_record_competency_result.py` are runnable
scripts; they read `FINAUT_CLIENT_ID`, `FINAUT_CLIENT_SECRET` and
`FINAUT_API_HOST` from the environment. Run with
`cd examples && python 01_basic_authentication.py`. The create/update
examples write real data on the host they point at.

## Gotchas

1. `userstatus.set_inactive()` / `set_withdrawn()` and other user-status
   calls take short appname codes (`'afr'`, `'krd'`, `'gos'`, ...), not URLs
   or ordning ids. Codes: `docs/appname_mapping.md`.
2. Creating a user in a franchise: department and company are given as URLs
   in the `work_for` object.
3. Inactive and withdrawn are separate setters with different meanings;
   `'aktiv'` cannot be set through the API.
4. A competency result can be recorded once; posting the same one again is
   a 400 (`FinAutAPIException`), not a second result.
5. `_refresh_token()` prints a `[DEBUG]` line even with `debug=False`.

## Security

- Credentials come from environment variables (or the gitignored `.env`),
  never from code.
- Debug mode prints request parameters (which can include persnr) but only
  the last 4 characters of the access token.
