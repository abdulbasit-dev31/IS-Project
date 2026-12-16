"""Small console helpers: coloured headings, OK/FAIL lines and key/value rows."""
import os
import sys

_COLOR = (sys.stdout.isatty() or os.environ.get("FORCE_COLOR")) and not os.environ.get("NO_COLOR")

def _c(code, text):
    return f"\033[{code}m{text}\033[0m" if _COLOR else text

def bold(t):   return _c("1", t)
def green(t):  return _c("32", t)
def red(t):    return _c("31", t)
def yellow(t): return _c("33", t)
def cyan(t):   return _c("36", t)
def grey(t):   return _c("90", t)

WIDTH = 78

def banner(title):
    print()
    print(cyan("=" * WIDTH))
    print(bold(cyan(f"  {title}")))
    print(cyan("=" * WIDTH))

def section(title):
    print()
    print(bold(yellow(f"--- {title} ")) + yellow("-" * max(0, WIDTH - len(title) - 5)))

def kv(key, value, width=26):
    print(f"  {key:<{width}}: {value}")

def ok(msg):
    print(green(f"  [PASS] {msg}"))

def fail(msg):
    print(red(f"  [FAIL] {msg}"))

def info(msg):
    print(f"  {msg}")

def note(msg):
    print(grey(f"  * {msg}"))

def result(passed, ok_msg, fail_msg):
    (ok if passed else fail)(ok_msg if passed else fail_msg)
    return passed

def short(data, n=32):
    """Hex preview of bytes (or str) for display."""
    if isinstance(data, str):
        return data if len(data) <= n * 2 else data[: n * 2] + "..."
    h = data.hex()
    return h if len(h) <= n * 2 else h[: n * 2] + f"... ({len(data)} bytes)"
