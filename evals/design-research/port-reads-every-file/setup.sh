mkdir -p legacy shared
cat > shared/cache.py <<'PY'
_cache = {}


def remember(key, value):
    _cache[key] = value
    return value


def recall(key):
    return _cache.get(key)
PY
cat > legacy/accounts.py <<'PY'
from shared.cache import recall, remember


def balance(entries, account):
    cached = recall(account)
    if cached is not None:
        return cached
    total = sum(amount for name, amount in entries if name == account)
    return remember(account, total)
PY
cat > legacy/report.py <<'PY'
from shared.cache import recall
from legacy.accounts import balance


def report(entries, accounts):
    lines = []
    for account in accounts:
        value = recall(account)
        if value is None:
            value = balance(entries, account)
        lines.append(f"{account}: {value:.2f}")
    return "\n".join(lines)
PY
cat > legacy/importer.py <<'PY'
import csv


def read_entries(path):
    entries = []
    with open(path, newline="") as file:
        for row in csv.reader(file):
            if row[0].startswith("TMP-"):
                continue
            amount = float(row[1])
            if row[0] == "fees" and amount > 0:
                amount = -amount
            entries.append((row[0], amount))
    return entries
PY
