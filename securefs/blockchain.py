"""Task 7 - Blockchain-style tamper-evident audit record (local hash chain).

Each block = {index, timestamp, event, previous_hash, nonce, hash}
hash = SHA-256(canonical JSON of every field except "hash").
A small proof-of-work (hash must start with DIFFICULTY zero hex digits) makes
re-computing a forged chain cost work; validation re-checks every link.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path

DIFFICULTY = 3
GENESIS_PREV = "0" * 64


def _canonical(block: dict) -> bytes:
    body = {k: block[k] for k in ("index", "timestamp", "event", "previous_hash", "nonce")}
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def compute_hash(block: dict) -> str:
    return hashlib.sha256(_canonical(block)).hexdigest()


def mine(block: dict, difficulty=DIFFICULTY) -> dict:
    block["nonce"] = 0
    target = "0" * difficulty
    while True:
        h = compute_hash(block)
        if h.startswith(target):
            block["hash"] = h
            return block
        block["nonce"] += 1


class AuditChain:
    def __init__(self, path=None, difficulty=DIFFICULTY):
        self.path = Path(path) if path else None
        self.difficulty = difficulty
        if self.path and self.path.exists():
            self.blocks = json.loads(self.path.read_text())
        else:
            self.blocks = [mine({"index": 0, "timestamp": self._ts(),
                                 "event": {"type": "GENESIS", "note": "audit chain created"},
                                 "previous_hash": GENESIS_PREV}, difficulty)]
            self.save()

    @staticmethod
    def _ts():
        return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    def save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.blocks, indent=2))

    def add_event(self, event: dict) -> dict:
        prev = self.blocks[-1]
        block = mine({"index": prev["index"] + 1, "timestamp": self._ts(), "event": event,
                      "previous_hash": prev["hash"]}, self.difficulty)
        self.blocks.append(block)
        self.save()
        return block

    def validate(self):
        """Return (valid, problems). Checks hash, PoW, link and index of every block."""
        problems = []
        for i, b in enumerate(self.blocks):
            recomputed = compute_hash(b)
            if recomputed != b.get("hash"):
                problems.append(f"Block {i}: stored hash {b.get('hash', '')[:16]}... != "
                                f"recomputed {recomputed[:16]}... (block contents altered)")
            if not b.get("hash", "").startswith("0" * self.difficulty):
                problems.append(f"Block {i}: proof-of-work not satisfied")
            if b.get("index") != i:
                problems.append(f"Block {i}: index field is {b.get('index')}")
            expected_prev = GENESIS_PREV if i == 0 else self.blocks[i - 1].get("hash")
            if b.get("previous_hash") != expected_prev:
                problems.append(f"Block {i}: previous_hash does not match block {i - 1} hash "
                                f"(chain link broken)")
        return not problems, problems

    def __len__(self):
        return len(self.blocks)
