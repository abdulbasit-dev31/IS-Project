"""JSON endpoints for Qila accounts, transfers and the shared audit chain.

The browser holds the directory; every request carries the records it needs
(see service.py). Nothing is written to disk.
"""
import time

from flask import Blueprint, jsonify, request

from . import blockchain, service
from .service import ServiceError, b64d

bp = Blueprint("qila", __name__)
MAX_CHAIN = 400


def _body():
    return request.get_json(force=True, silent=True) or {}


def _guard(fn):
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except ServiceError as e:
            return jsonify(error=str(e)), 400
        except (KeyError, TypeError, ValueError) as e:
            return jsonify(error=f"bad request ({type(e).__name__})"), 400
    wrapper.__name__ = fn.__name__
    return wrapper


@bp.post("/api/org/init")
@_guard
def org_init():
    return jsonify(service.org_init())


@bp.post("/api/auth/signup")
@_guard
def signup():
    d = _body()
    rec = service.signup(d["org"], d.get("username"), d.get("password"), d.get("name"),
                         d.get("role"), d.get("organisation"), d.get("email", ""))
    return jsonify(record=rec)


@bp.post("/api/auth/signin")
@_guard
def signin():
    d = _body()
    return jsonify(service.signin(d["org"], d["record"], d.get("password", "")))


@bp.post("/api/auth/password")
@_guard
def password():
    d = _body()
    return jsonify(record=service.change_password(d["record"], d.get("old", ""), d.get("new", "")))


@bp.post("/api/transfer/send")
@_guard
def send():
    d = _body()
    data = b64d(d.get("data", ""))
    res = service.send(d["org"], d["sender"], d.get("password", ""), d["recipient"], data,
                       d.get("file_name"), d.get("cipher"), d.get("transport"),
                       d.get("subject", ""), d.get("patient", ""), bool(d.get("mitm")))
    return jsonify(res)


@bp.post("/api/transfer/open")
@_guard
def open_():
    d = _body()
    return jsonify(service.open_package(d["org"], d["receiver"], d.get("password", ""),
                                        d["package"], d.get("attack", "none")))


def _chain(blocks):
    c = blockchain.AuditChain(None)
    if blocks:
        c.blocks = blocks
    return c


@bp.post("/api/audit/append")
@_guard
def audit_append():
    d = _body()
    c = _chain(d.get("blocks"))
    if len(c.blocks) >= MAX_CHAIN:
        raise ServiceError("audit chain is full in this demo, reset it from Settings")
    ev = d.get("event") or {}
    allowed = ("type", "sender", "receiver", "file_name", "file_sha256", "cipher", "key_transport",
               "package_id", "reason", "user", "note")
    event = {k: str(ev[k])[:120] for k in allowed if k in ev}
    event.setdefault("type", "NOTE")
    t = time.perf_counter()
    b = c.add_event(event)
    return jsonify(blocks=c.blocks, block=b, mined_ms=round((time.perf_counter() - t) * 1000, 1))


@bp.post("/api/audit/validate")
@_guard
def audit_validate():
    c = _chain(_body().get("blocks"))
    v, problems = c.validate()
    bad = sorted({int(p.split(":")[0].split()[1]) for p in problems})
    return jsonify(valid=v, problems=problems, bad=bad, length=len(c.blocks))
