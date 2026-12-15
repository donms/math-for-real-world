"""Fetch and fingerprint the two primary policy documents (official web pages)."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
SOURCES = {
    "mof_2026_31_announcement.html": "https://szs.mof.gov.cn/zhengcefabu/202612/t20261214_4006479.htm",
    "mof_2026_31_qa.html": "http://m.mof.gov.cn/zcjd/202612/t20261214_4006482.htm",
}
rows = []
for name, url in SOURCES.items():
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (math-for-real-world source check)"})
    with urlopen(req, timeout=45) as r:
        body = r.read(8_000_000)
        rows.append({"file": f"data/raw/{name}", "url": r.geturl(), "status": r.status, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest(), "checked_at_utc": datetime.now(timezone.utc).isoformat()})
    (RAW / name).write_bytes(body)
    print(name, len(body), rows[-1]["sha256"][:12])
(ROOT / "data" / "sources.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
