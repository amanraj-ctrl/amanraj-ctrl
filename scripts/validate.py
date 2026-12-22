#!/usr/bin/env python3
"""Check the generated page: valid SVG, nothing GitHub would block, no missing or stray files. --links also checks URLs."""
import pathlib, re, sys, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
readme = (ROOT / "README.md").read_text()
bad = []

used = set(re.findall(r'(?:src|srcset)="(assets/[^"]+)"', readme))
have = {f"assets/{f.name}" for f in (ROOT / "assets").glob("*.svg")}
bad += [f"missing file: {f}" for f in sorted(used - have)] + [f"unused file: {f}" for f in sorted(have - used)]
bad += [f"image without alt text: {t[:80]}" for t in re.findall(r"<img [^>]*>", readme) if not re.search(r'alt="[^"]+"', t)]

for f in sorted((ROOT / "assets").glob("*.svg")):
    raw = f.read_text()
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        bad.append(f"{f.name}: {e}")
        continue
    ids = [e.get("id") for e in root.iter() if e.get("id")]
    refs = set(re.findall(r"url\(#([\w-]+)\)", raw))
    bad += [f"{f.name}: broken reference #{r}" for r in refs - set(ids)] + [f"{f.name}: duplicate id {i}" for i in {i for i in ids if ids.count(i) > 1}]
    bad += [f"{f.name}: {e.tag.split('}')[1]} is not allowed" for e in root.iter() if e.tag.split("}")[1] in ("script", "foreignObject", "iframe")]
    bad += [f"{f.name}: loads {u}" for u in re.findall(r'(?:href="|url\()(https?:[^")]+)', raw)]
    names = set(re.findall(r"@keyframes ([\w-]+)", raw))
    bad += [f"{f.name}: unknown animation {a}" for a in set(re.findall(r"animation:([\w-]+)", raw)) - names - {"none"}]
    if "prefers-reduced-motion" not in raw:
        bad.append(f"{f.name}: no reduced-motion rule")
    if f.stat().st_size > 400_000:
        bad.append(f"{f.name}: {f.stat().st_size // 1024} KB is too heavy")



def status(url):
    for attempt in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10).status
        except urllib.error.HTTPError as e:
            return e.code
        except OSError as e:
            code = type(e).__name__
    return code


if "--links" in sys.argv:
    urls = sorted(set(re.findall(r'https://[^\s")]+', readme)))
    with ThreadPoolExecutor(8) as pool:
        for url, code in zip(urls, pool.map(status, urls)):
            blocked = "linkedin.com" in url and code in (999, 403, 429)  # LinkedIn refuses every script
            print(f"{code} {url}" + (" (blocks scripts, check by hand)" if blocked else ""))
            if code != 200 and not blocked:
                bad.append(f"link failed: {url} ({code})")

print("\n".join(bad) or f"OK: {len(have)} SVG files")
sys.exit(bool(bad))
