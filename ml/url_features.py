import math
import re
from urllib.parse import urlparse

SUSPICIOUS_KEYWORDS = [
    "login", "verify", "secure", "account", "update", "confirm",
    "bank", "signin", "webscr", "password", "free", "bonus",
    "click", "urgent", "suspend", "limited", "wallet", "gift",
]
SHORTENERS = ["bit.ly", "tinyurl", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly"]
IP_PATTERN = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")
PORT_PATTERN = re.compile(r":\d+$")

# Matches the "<index>    <value>\nName: <col>, dtype: object" artifact baked
# into this dataset's QR images (a pandas Series repr got encoded instead of
# the raw URL string).
PANDAS_SERIES_REPR_RE = re.compile(r"^\d+\s+(.*)\nName:\s*\S+,\s*dtype:\s*object$", re.DOTALL)


def clean_payload(raw):
    if not raw:
        return raw
    m = PANDAS_SERIES_REPR_RE.match(raw.strip())
    if m:
        return m.group(1).strip()
    return raw.strip()


def shannon_entropy(s):
    if not s:
        return 0.0
    length = len(s)
    freq = {c: s.count(c) for c in set(s)}
    return -sum((f / length) * math.log2(f / length) for f in freq.values())


def extract_url_features(raw_payload):
    feats = {
        "payload_length": 0, "payload_entropy": 0.0, "payload_truncated": 0, "is_url": 0,
        "url_length": 0, "domain_length": 0, "path_length": 0,
        "num_dots": 0, "num_hyphens": 0, "num_digits": 0,
        "num_special_chars": 0, "num_subdomains": 0, "num_query_params": 0,
        "has_ip_address": 0, "has_at_symbol": 0, "is_https": 0,
        "has_suspicious_keyword": 0, "is_shortened": 0, "has_port": 0,
    }
    payload = clean_payload(raw_payload)
    if not payload:
        return feats

    feats["payload_length"] = len(payload)
    feats["payload_entropy"] = shannon_entropy(payload)
    feats["payload_truncated"] = int(payload.endswith("..."))

    try:
        parsed = urlparse(payload if re.match(r"^[a-zA-Z]+://", payload) else f"http://{payload}")
    except ValueError:
        return feats

    looks_like_url = bool(parsed.netloc)
    feats["is_url"] = int(looks_like_url)

    if looks_like_url:
        try:
            feats["url_length"] = len(payload)
            feats["domain_length"] = len(parsed.netloc)
            feats["path_length"] = len(parsed.path)
            feats["num_dots"] = payload.count(".")
            feats["num_hyphens"] = payload.count("-")
            feats["num_digits"] = sum(c.isdigit() for c in payload)
            feats["num_special_chars"] = len(re.findall(r"[^a-zA-Z0-9./:\-]", payload))
            feats["num_subdomains"] = max(parsed.netloc.count(".") - 1, 0)
            feats["num_query_params"] = len(parsed.query.split("&")) if parsed.query else 0
            feats["has_ip_address"] = int(bool(IP_PATTERN.match(parsed.hostname or "")))
            feats["has_at_symbol"] = int("@" in payload)
            feats["is_https"] = int(parsed.scheme == "https")
            feats["has_suspicious_keyword"] = int(any(k in payload.lower() for k in SUSPICIOUS_KEYWORDS))
            feats["is_shortened"] = int((parsed.hostname or "") in SHORTENERS)   
            feats["has_port"] = int(bool(PORT_PATTERN.search(parsed.netloc)))
        except ValueError:
            pass

    return feats