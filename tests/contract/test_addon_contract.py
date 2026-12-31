"""One contract for every Hybrid Cloud Works add-on, checked against the app itself, in this process and offline.

The rules are in `addon-contract.json`, each with its section of the AddOn integration standard and one plain
sentence. A failure starts with the rule that is broken. A rule with no check here, or a check with no rule, fails too.

SHARED FILES. `addon-contract.json` is the same in all four add-on repositories, and this file is the same in the three
Python ones (Migrate Orchestrator, a Node add-on, checks the same rules in `addon-contract.test.mjs`). What differs
between add-ons is in `addon_under_test.py`. `addon-contract.sha256` holds the fingerprint of each shared file, and the
last test here compares them, so a change made in one repository alone stops there and says what to do:

1. make the same change in every repository that has the file;
2. put the new fingerprint in each `addon-contract.sha256` (the failing test prints it).

No repository can see the others offline. This Bash line prints the four fingerprint files; each file name must have
one fingerprint wherever it appears:

    for r in CloudAssessor CloudCrawler NetworkEyes MigrateOrchestrator; do echo "$r"; gh api -H "Accept: application/vnd.github.raw" "repos/saulpatinojr/HCW-${r}_AddOn/contents/tests/contract/addon-contract.sha256"; done
"""  # noqa: E501 - a command is pasted as one line

import hashlib
import io
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from .addon_under_test import (
    ADDON_ID,
    EVALUATION,
    ID_FIELD,
    PANE_FILES,
    TURNSTILE_ACTION,
    UPLOAD_PATH,
    EditionBoundaryError,
    assert_lab_cannot_reach_azure,
    create_app,
    make_settings,
    upload_body,
)

HERE = Path(__file__).parent
CONTRACT = json.loads((HERE / "addon-contract.json").read_text(encoding="utf-8"))
RULES = CONTRACT["rules"]
VALUES = CONTRACT["values"]
JSON = {"content-type": "application/json"}
SITE = "https://hybridcloudworks.com"
STRANGER = "https://hybridcloudworks.com.evil.example"
CHECKS = {}


def check(rule_id):
    def register(function):
        CHECKS[rule_id] = function
        return function

    return register


@contextmanager
def running(*, verifier=None, **settings):
    """The app with a client. An error that escapes the app is raised here, as the real server would log it."""
    settings.setdefault("rate_limit_posts", 1_000)
    with TestClient(create_app(make_settings(**settings), verifier=verifier, sweep=False)) as client:
        yield client


def upload(client, body=None, **headers):
    names = {key.replace("_", "-"): value for key, value in headers.items()}
    return client.post(UPLOAD_PATH, content=upload_body() if body is None else body, headers=JSON | names)


def created(client):
    response = upload(client)
    assert response.status_code == 201, f"a valid upload answered {response.status_code}: {response.text[:200]}"
    body = response.json()
    return f"{UPLOAD_PATH}/{body[ID_FIELD]}", {"x-owner-token": body["ownerToken"]}, body


def expect_error(response, code, status=None):
    status = status or VALUES["errorStatus"][code]
    assert response.status_code == status, f"expected {status} {code}, got {response.status_code}"
    body = response.json()
    assert set(body) == {"error"}, f"the {status} answer is not {{error: ...}}"
    error = body["error"]
    assert {"code", "message"} <= set(error) <= {"code", "message", "details"}, f"the {status} error has {set(error)}"
    assert error["code"] == code, f"the {status} answer says {error['code']}, not {code}"
    assert error["message"] and isinstance(error["message"], str)
    assert not re.search(r"://|Traceback|\.py\b|[A-Za-z]:\\|/app/", error["message"]), "the message shows internals"


def verification(answer):
    """A stand-in for the human-verification service: `good` is confirmed, anything else gets `answer`."""

    def opener(request, timeout):
        if b"response=good" in request.data:
            return json.dumps({"success": True, "action": TURNSTILE_ACTION}).encode()
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer).encode()

    return opener


GATED = {"turnstile_secret": "secret-value", "turnstile_site_key": "site-key", "allow_no_turnstile": False}


@contextmanager
def broken(client):
    """Make the next upload fail in a way nobody planned for, with visitor text in the error."""

    def fail(*args, **kwargs):
        raise RuntimeError("visitor-secret-0 /subscriptions/00000000-0000-0000-0000-000000000001")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(client.app.state.limiter, "acquire", fail)
        yield


@check("health-shape")
def health_shape():
    with running(site_origins=(SITE,), **GATED) as client:
        response = client.get("/api/health")
        body = response.json()
    assert response.status_code == 200 and body["ok"] is True
    assert body["id"] == ADDON_ID
    assert re.fullmatch(r"\d+\.\d+\.\d+", body["version"]), "version is not major.minor.patch"
    assert isinstance(body["edition"], str) and 0 < len(body["edition"]) <= 40, "edition"
    names = body["capabilities"]
    assert 0 < len(names) <= 20 and all(isinstance(n, str) and 0 < len(n) <= 40 for n in names), "capabilities"
    asked = datetime.fromisoformat(body["asOf"])
    assert abs(datetime.now(UTC) - asked) < timedelta(minutes=1), "asOf is not the time of the answer"
    assert body["turnstile"] == {"required": True, "siteKey": "site-key"}, "turnstile"
    assert body["siteOrigins"] == [SITE], "siteOrigins"


@check("health-while-busy")
def health_while_busy():
    asked, release = threading.Event(), threading.Event()

    def slow(request, timeout):
        asked.set()
        release.wait(4)
        return json.dumps({"success": True, "action": TURNSTILE_ACTION}).encode()

    with running(verifier=slow, **GATED) as client, ThreadPoolExecutor(1) as pool:
        waiting = pool.submit(upload, client, x_turnstile_token="good")
        assert asked.wait(4), "the upload never reached the verification service"
        started = time.monotonic()
        status = client.get("/api/health").status_code
        took = time.monotonic() - started
        release.set()
        assert waiting.result().status_code == 201
    assert status == 200 and took < 1, f"health took {took:.1f} s while one upload waited"


@check("headers-everywhere")
def headers_everywhere():
    preflight = {"access-control-request-method": "POST"}
    with running(allowed_origins=(SITE,), max_upload_bytes=100_000) as client:
        version = client.get("/api/health").json()["version"]
        answers = {
            "the page": client.get("/"),
            "health": client.get("/api/health"),
            "a result": upload(client),
            "400": upload(client, b"[{"),
            "404": client.get("/api/nope"),
            "404 page": client.get("/nope.html"),
            "405": client.post("/api/health"),
            "413": upload(client, b" " * 100_001),
            "415": client.post(UPLOAD_PATH, content=b"<x/>", headers={"content-type": "application/xml"}),
            "allowed preflight": client.options(UPLOAD_PATH, headers=preflight | {"origin": SITE}),
            "refused preflight": client.options(UPLOAD_PATH, headers=preflight | {"origin": STRANGER}),
        }
        with broken(client):
            answers["500"] = upload(client)
    assert [answers[n].status_code for n in ("a result", "413", "500")] == [201, 413, 500]
    expected = VALUES["headers"] | {"x-addon-id": ADDON_ID, "x-addon-version": version}
    for name, answer in answers.items():
        for header, value in expected.items():
            assert answer.headers.get(header) == value, f"{name}: {header} is {answer.headers.get(header)!r}"


def policy(response):
    parts = [part.split() for part in response.headers["content-security-policy"].split(";") if part.strip()]
    return {name: values for name, *values in parts}


@check("content-security-policy")
def content_security_policy():
    verification_origin = VALUES["verificationOrigin"]
    for site_key in (None, "site-key"):
        with running(turnstile_site_key=site_key) as client:
            directives = policy(client.get("/"))
        for name, allowed in VALUES["contentSecurityPolicy"].items():
            allowed = {verification_origin if v == "{verification}" else v for v in allowed}
            if site_key is None:
                allowed.discard(verification_origin)
            given = set(directives.get(name, ()))
            assert given and given <= allowed | {"'none'"}, f"{name} is {sorted(given)}, the standard allows {allowed}"
        frames = directives.get("frame-src", ["'self'"])
        assert (verification_origin in frames) == (site_key is not None), f"frame-src is {frames}"


@check("framing")
def framing():
    with running() as client:
        page = client.get("/")
    assert policy(page)["frame-ancestors"] == ["'none'"] and page.headers.get("x-frame-options") == "DENY", "by default"
    with running(frame_ancestors=SITE) as client:
        page = client.get("/")
    assert policy(page)["frame-ancestors"] == [SITE] and "x-frame-options" not in page.headers, "with the site named"


@check("cache-control")
def cache_control():
    with running() as client:
        path, owner, _ = created(client)
        assert client.get("/").headers["cache-control"] == "no-cache", "the page"
        for answer in (client.get("/api/health"), client.get(path, headers=owner), client.get("/api/nope")):
            assert answer.headers["cache-control"] == "no-store", answer.url.path
        with broken(client):
            assert upload(client).headers.get("cache-control") == "no-store", "a 500"


@check("cors-exact-origin")
def cors_exact_origin():
    preflight = {"access-control-request-method": "POST"}
    allow = "access-control-allow-origin"
    with running(allowed_origins=(SITE,)) as client:
        answer = client.options(UPLOAD_PATH, headers=preflight | {"origin": SITE})
        assert answer.status_code == 204 and answer.headers[allow] == SITE, "an origin on the list"
        assert client.get("/api/health", headers={"origin": SITE}).headers[allow] == SITE
        answer = client.options(UPLOAD_PATH, headers=preflight | {"origin": STRANGER})
        assert answer.status_code == 403 and allow not in answer.headers, "an origin that is not on the list"
        assert allow not in client.get("/api/health", headers={"origin": STRANGER}).headers
    with running() as client:
        answer = client.options(UPLOAD_PATH, headers=preflight | {"origin": SITE})
        assert answer.status_code == 403, "an empty list lets nobody in"


@check("error-shape")
def error_shape():
    with running() as client:
        expect_error(upload(client, b"[{"), "invalid_json")
        nested = upload(client, b"[" * 200_000)  # brackets nested too deep to read: a refusal, not a failure of ours
        assert nested.status_code in (400, 422), f"JSON nested too deep answered {nested.status_code}"
        expect_error(nested, nested.json()["error"]["code"], nested.status_code)
        expect_error(client.get("/api/nope"), "not_found")
        expect_error(client.post("/api/health"), "method_not_allowed")
        wrong_type = client.post(UPLOAD_PATH, content=b"<x/>", headers={"content-type": "application/xml"})
        expect_error(wrong_type, "unsupported_media_type")
        with broken(client):
            expect_error(upload(client), "internal_error")


@check("upload-size-limit")
def upload_size_limit():
    too_big = b" " * (VALUES["maxUploadBytes"] + 1)

    def in_pieces():
        for start in range(0, len(too_big), 1 << 20):
            yield too_big[start : start + (1 << 20)]

    with running() as client:
        expect_error(upload(client, too_big), "too_large")
        expect_error(upload(client, in_pieces()), "too_large")


@check("upload-row-limit")
def upload_row_limit():
    with running() as client:
        expect_error(upload(client, upload_body(VALUES["maxRows"] + 1)), "too_many_rows")


@check("rate-limit")
def rate_limit():
    with running(rate_limit_posts=2) as client:
        assert [upload(client).status_code for _ in range(2)] == [201, 201]
        answer = upload(client)
        expect_error(answer, "rate_limited")
        assert int(answer.headers["retry-after"]) >= 1
        assert client.get("/api/health").status_code == 200, "reading is not limited"


@check("client-address")
def client_address():
    with running(rate_limit_posts=1) as client:
        assert upload(client, x_forwarded_for="203.0.113.1").status_code == 201
        assert upload(client, x_forwarded_for="203.0.113.2").status_code == 429, "the header was believed"
    with running(rate_limit_posts=1, trust_proxy=True) as client:
        assert upload(client, x_forwarded_for="203.0.113.1, 10.0.0.1").status_code == 201
        assert upload(client, x_forwarded_for="203.0.113.1").status_code == 429, "the same client got a second go"
        assert upload(client, x_forwarded_for="203.0.113.2").status_code == 201, "another client was held back"


@check("concurrency-limit")
def concurrency_limit():
    module, name = EVALUATION
    real, release, both, lock, inside = (
        getattr(module, name),
        threading.Event(),
        threading.Event(),
        threading.Lock(),
        [],
    )

    def held(*args, **kwargs):
        with lock:
            inside.append(1)
            if len(inside) == 2:
                both.set()
        release.wait(6)
        return real(*args, **kwargs)

    with (
        pytest.MonkeyPatch.context() as patch,
        running(max_concurrent=2) as client,
        ThreadPoolExecutor(2) as pool,
    ):
        patch.setattr(module, name, held)
        first = [pool.submit(upload, client) for _ in range(2)]
        try:
            assert both.wait(4), "two uploads are allowed at once, but the second waited for the first"
            started = time.monotonic()
            assert client.get("/api/health").status_code == 200 and time.monotonic() - started < 1, "health waited too"
            answer = upload(client)
            expect_error(answer, "overloaded")
            assert int(answer.headers["retry-after"]) >= 1
        finally:
            release.set()
        assert [f.result().status_code for f in first] == [201, 201]
        assert upload(client).status_code == 201, "the place was not given back"


@check("human-verification")
def human_verification():
    with running(allow_no_turnstile=False) as client:
        expect_error(upload(client), "turnstile_not_configured")
    refusals = {
        "a refused token": {"success": False, "error-codes": ["invalid-input-response"]},
        "a refusal without reasons": {"success": False, "error-codes": None},
        "an answer that is not the documented shape": ["yes"],
        "a service that does not answer": TimeoutError(),
    }
    for name, answer in refusals.items():
        with running(verifier=verification(answer), **GATED) as client:
            response = upload(client, x_turnstile_token="bad")
            assert response.status_code == 403, f"{name} answered {response.status_code}"
            expect_error(response, "turnstile_failed")
    with running(verifier=verification({}), **GATED) as client:
        expect_error(upload(client), "turnstile_failed")
        assert upload(client, x_turnstile_token="good").status_code == 201


@check("owner-token")
def owner_token():
    with running() as client:
        path, owner, body = created(client)
        assert client.get(path, headers=owner).status_code == 200
        unknown = f"{UPLOAD_PATH}/00000000-0000-0000-0000-000000000001"
        refused = [
            client.get(path),
            client.get(path, headers={"x-owner-token": "wrong"}),
            client.delete(path, headers={"x-owner-token": "wrong"}),
            client.get(unknown, headers=owner),
        ]
        for answer in refused:
            expect_error(answer, "not_found")
        assert len({answer.text for answer in refused}) == 1, "the answers tell the cases apart"
        assert client.get(path, headers=owner).status_code == 200, "a wrong token deleted the result"
        assert body["ownerToken"] not in repr(vars(client.app.state.store)), "the token is kept in clear"


@check("expiry")
def expiry():
    with running() as client:
        path, owner, body = created(client)
        lifetime = datetime.fromisoformat(body["expiresAt"]) - datetime.now(UTC)
        assert abs(lifetime - timedelta(minutes=VALUES["ttlMinutes"])) < timedelta(minutes=1), f"expiresAt: {lifetime}"
        store = client.app.state.store
        store._clock = lambda: time.monotonic() + VALUES["ttlMinutes"] * 60 - 60
        assert client.get(path, headers=owner).status_code == 200, "gone a minute early"
        store._clock = lambda: time.monotonic() + VALUES["ttlMinutes"] * 60 + 1
        expect_error(client.get(path, headers=owner), "not_found")


@check("delete")
def delete():
    with running() as client:
        path, owner, _ = created(client)
        assert client.delete(path, headers=owner).status_code == 200
        expect_error(client.get(path, headers=owner), "not_found")


@check("stored-limit")
def stored_limit():
    assert make_settings().max_items == VALUES["maxStored"], "the default"
    with running(max_items=2) as client:
        results = [created(client) for _ in range(3)]
        assert client.app.state.store.size <= 2
        found = [client.get(path, headers=owner).status_code for path, owner, _ in results]
    assert (found[0], found[-1]) == (404, 200), "the oldest should have gone and the newest stayed"


@check("nothing-in-the-browser")
def nothing_in_the_browser():
    with running() as client:
        path, owner, _ = created(client)
        for answer in (client.get("/"), client.get("/api/health"), upload(client), client.get(path, headers=owner)):
            assert "set-cookie" not in answer.headers
    for file in PANE_FILES:
        used = re.findall(r"document\.cookie|localStorage|sessionStorage|indexedDB", file.read_text(encoding="utf-8"))
        assert not used, f"{file.name} uses {used}"


@check("content-free-logs")
def content_free_logs():
    log = io.StringIO()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "stderr", log)
        with running(log_silent=False, verifier=verification({}), **GATED) as client:
            body = upload(client, x_turnstile_token="good").json()
            upload(client, x_turnstile_token="bad-visitor-token")
            with broken(client):
                upload(client, x_turnstile_token="good")
    create_app(make_settings())  # the log switch is one for the whole process: leave it off, as the other tests expect
    written = log.getvalue()
    assert "unhandled_error" in written, "an unexpected failure left no line in the log"
    for private in ("visitor-secret", "bad-visitor-token", body["ownerToken"], "secret-value"):
        assert private not in written, "the log holds visitor content or a token"


@check("edition-boundary")
def edition_boundary():
    with running() as client:
        assert client.get("/api/health").json()["azureConnectivity"] == "disabled-by-design"
    for name in VALUES["identityVariables"]:
        with pytest.raises(EditionBoundaryError):
            assert_lab_cannot_reach_azure({name: "x"})


@check("pane-protocol")
def pane_protocol():
    pane = "\n".join(file.read_text(encoding="utf-8") for file in PANE_FILES)
    assert VALUES["unavailableSentence"] in pane, "the unavailable sentence is missing or reworded"
    assert "hcw-addon" in pane and f"'{ADDON_ID}'" in pane, "the message type or the add-on's id is missing"
    assert not re.search(r"postMessage\([^;]*,\s*['\"]\*['\"]", pane), "a message is posted to every origin"


@pytest.mark.parametrize("rule_id", sorted(RULES.keys() | CHECKS.keys()))
def test_addon_keeps_the_rule(rule_id):
    assert rule_id in CHECKS, f"addon-contract.json has the rule '{rule_id}', and nothing here checks it"
    assert rule_id in RULES, f"'{rule_id}' is checked here, and addon-contract.json does not have it"
    rule = RULES[rule_id]
    try:
        CHECKS[rule_id]()
    except (Exception, pytest.fail.Exception) as exc:
        where = f"{CONTRACT['standard']}, section {rule['section']}"
        pytest.fail(f"RULE BROKEN: {rule_id}. {rule['text']}\n{type(exc).__name__}: {exc}\nThe standard: {where}")


def test_the_shared_files_were_not_changed_here_alone():
    recorded = dict(reversed(line.split()) for line in (HERE / "addon-contract.sha256").read_text().splitlines())
    assert set(recorded) == {"addon-contract.json", Path(__file__).name}
    for name, fingerprint in recorded.items():
        content = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(content).hexdigest() == fingerprint, (
            f"tests/contract/{name} is shared by the add-on repositories and was changed here. Make the same change in "
            f"the others, then put {hashlib.sha256(content).hexdigest()} in addon-contract.sha256 in each of them."
        )
