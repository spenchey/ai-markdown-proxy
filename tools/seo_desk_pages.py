#!/usr/bin/env python3
"""Generate AI-mirror answer pages from approved DealerOn page packages.

Input per page: PASTE-BODY.html + PAGE-SETTINGS.txt (the files sent to DealerOn).
Output per page: answer_pages/<slug>.md and answer_pages/<slug>.json, with a
canonical link to the group-site URL (the DealerOn page is the original).

The body wording is converted, never rewritten. Only pages listed in
tools/seo_desk_manifest.json are built, so nothing unapproved can appear.

Usage (stdlib only; run from the repo root):
  python3 tools/seo_desk_pages.py build   --root towns=<dir-or-zip> --root aeo=<dir-or-zip>
  python3 tools/seo_desk_pages.py add     --batch 01b --root-name towns --folder car-dealer-near-fort-dodge-iowa \
                                          --town "Fort Dodge" --dealer-key motorinnautogroup
  python3 tools/seo_desk_pages.py check   # house-rule gate over every mirror page
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ANSWER_DIR = REPO / "answer_pages"
MANIFEST = Path(__file__).resolve().parent / "seo_desk_manifest.json"
CONTENT_DIRS = [REPO / "answer_pages", REPO / "content"]

MAIN_PHONE = "712-792-5000"
FOUNDED = "1937"
GROUP_HOST = "www.motorinnautogroup.com"
GENERATED = "2026-12-07"

# ---------------------------------------------------------------- house rules
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
TEL_HREF_RE = re.compile(r"tel:\+?[\d\s().-]+")
FOUNDING_RE = re.compile(r"\b(?:since|founded(?:\s+in)?|established(?:\s+in)?|est\.|in business since|serving[^.\n]{0,40}? since)\s+(\d{4})\b", re.I)
# A year in a sentence about the town (its history, not ours) is not a founding claim for Motor Inn.
TOWN_SUBJECT_RE = re.compile(r"\b(?:the town|the city|this town|town itself|city itself|the county|the village|was platted|was incorporated|county seat)\b", re.I)


def founding_claims(text: str):
    """Founding-year matches that speak about Motor Inn, skipping sentences about a town's own history."""
    for m in FOUNDING_RE.finditer(text):
        start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
        end = text.find(".", m.end())
        after = text[m.end(): (end if end != -1 else len(text))][:60]
        if TOWN_SUBJECT_RE.search(text[start:m.start()]) or re.match(r"\s*(?:the town|the city|this town|the county|the village)\b", after, re.I):
            continue
        yield m


BANNED = [
    r"\bpopular\w*", r"\bbest[- ]sell\w*", r"\btop[- ]sell\w*", r"\bmost[- ](?:bought|wanted|searched|requested)\b",
    r"\bfast[- ]moving\b", r"\bsells? (?:fast|quickly)\b", r"\bselling fast\b", r"\bin demand\b", r"\bhot (?:seller|model|item)\w*",
    r"\baging\b", r"\bdays on (?:the )?lot\b", r"\bsitting (?:on the lot|for)\b", r"\bmust go\b",
    r"\bhurry\b", r"\bact now\b", r"\bact fast\b", r"\blimited[- ]time\b", r"\bdon'?t miss\b", r"\blast chance\b",
    r"\bwon'?t last\b", r"\bwhile (?:they|supplies) last\b", r"\bends? (?:soon|today|tonight)\b", r"\btoday only\b",
    r"\bbefore (?:it'?s|they'?re) gone\b", r"\bgoing fast\b", r"\bone[- ]of[- ]a[- ]kind\b", r"\b#\s?1\b", r"\bnumber one\b",
]
BANNED_RE = re.compile("|".join(BANNED), re.I)
OFFER_RE = re.compile(r"\b(?:apr|rebate|incentive|0%|lease (?:deal|special|payment)|cash back|\$\s?\d+\s?/\s?mo)\b|\d\s?%\s?(?:apr|off)", re.I)


def check_text(label: str, text: str, dealer_keys: tuple[str, ...] = ()) -> list[str]:
    """Return a list of house-rule problems for one mirror page."""
    problems: list[str] = []
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if digits not in ("7127925000", "17127925000"):
            problems.append(f"{label}: phone number other than {MAIN_PHONE}: {m.group(0)!r}")
    for m in TEL_HREF_RE.finditer(text):
        if re.sub(r"\D", "", m.group(0)) not in ("7127925000", "17127925000"):
            problems.append(f"{label}: tel link other than {MAIN_PHONE}: {m.group(0)!r}")
    for m in founding_claims(text):
        if m.group(1) != FOUNDED:
            problems.append(f"{label}: founding year {m.group(1)} (must be since {FOUNDED}): {m.group(0)!r}")
    for m in BANNED_RE.finditer(text):
        problems.append(f"{label}: banned wording {m.group(0)!r}")
    if dealer_keys and len(dealer_keys) == 1 and dealer_keys[0] != "motorinnautogroup":
        other = "Toyota" if dealer_keys[0] == "motorinnchevy" else "Chevrolet|Chevy"
        if OFFER_RE.search(text) and re.search(other, text):
            problems.append(f"{label}: offer wording together with the other make on a single-make host")
    return problems


# ------------------------------------------------------------ html -> markdown
class _ToMarkdown(HTMLParser):
    """Converts the PASTE-BODY content column (id=customContent or whole body) to Markdown."""

    BLOCK = {"h1", "h2", "h3", "p", "ul", "ol", "li", "address"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.buf: list[str] = []
        self.list_stack: list[dict] = []
        self.href: list[str | None] = []
        self.skip = 0           # inside the sidebar column
        self.depth = 0
        self.col_depth: int | None = None
        self.mode = "para"
        self.has_column = False

    # block helpers
    def _flush(self, prefix: str = "") -> None:
        text = re.sub(r"[ \t\r\n]+", " ", "".join(self.buf)).strip()
        self.buf = []
        if text:
            self.out.append(prefix + text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div":
            self.depth += 1
            if a.get("id") == "customSidebar":
                self.skip = self.depth
            if a.get("id") == "customContent":
                self.has_column = True
        if self.skip:
            return
        if tag in ("h1", "h2", "h3", "p", "address"):
            self._flush()
            self.mode = tag
        elif tag in ("ul", "ol"):
            self._flush()
            self.list_stack.append({"type": tag, "n": 0})
        elif tag == "li":
            self._flush()
            st = self.list_stack[-1] if self.list_stack else {"type": "ul", "n": 0}
            st["n"] += 1
            self.mode = "li"
            self.li_prefix = f"{st['n']}. " if st["type"] == "ol" else "- "
        elif tag == "a":
            href = a.get("href")
            self.href.append(href)
            if href and not href.startswith("tel:"):
                self.buf.append("[")
        elif tag in ("strong", "b"):
            self.buf.append("**")
        elif tag == "br":
            self.buf.append(" ")

    def handle_endtag(self, tag):
        if tag == "div":
            if self.skip and self.depth == self.skip:
                self.skip = 0
            self.depth -= 1
            return
        if self.skip:
            return
        if tag in ("h1", "h2", "h3"):
            self._flush("#" * int(tag[1]) + " ")
            self.mode = "para"
        elif tag in ("p", "address"):
            self._flush()
            self.mode = "para"
        elif tag == "li":
            self._flush(self.li_prefix)
            self.mode = "para"
        elif tag in ("ul", "ol"):
            if self.list_stack:
                self.list_stack.pop()
            self.out.append("")  # blank line ends list
        elif tag == "a":
            href = self.href.pop() if self.href else None
            if href and not href.startswith("tel:"):
                self.buf.append(f"]({href})")
        elif tag in ("strong", "b"):
            self.buf.append("**")

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


def html_to_markdown(body_html: str) -> str:
    p = _ToMarkdown()
    p.feed(body_html)
    p._flush()
    lines: list[str] = []
    prev_list = False
    for chunk in p.out:
        is_item = bool(re.match(r"(?:- |\d+\. )", chunk))
        if chunk == "":
            prev_list = False
            continue
        if lines and not (is_item and prev_list):
            lines.append("")
        lines.append(chunk)
        prev_list = is_item
    return "\n".join(lines).strip() + "\n"


# ------------------------------------------------------------------ sources
class Source:
    """A directory or a zip file holding <folder>/PASTE-BODY.html etc."""

    def __init__(self, path: str, inner: str = "") -> None:
        self.path = Path(path).expanduser()
        self.inner = inner
        self.zip = zipfile.ZipFile(self.path) if self.path.suffix == ".zip" else None
        if self.zip and not inner:
            names = [n for n in self.zip.namelist() if n.endswith("PASTE-BODY.html")]
            self.inner = names[0].split("/")[0] if names else ""

    def read_file(self, name: str) -> str:
        if self.zip:
            return self.zip.read(f"{self.inner}/{name}".lstrip("/")).decode("utf-8")
        return (self.path / name).read_text(encoding="utf-8")

    def read(self, folder: str, name: str) -> str:
        if self.zip:
            return self.zip.read(f"{self.inner}/{folder}/{name}".lstrip("/")).decode("utf-8")
        return (self.path / folder / name).read_text(encoding="utf-8")


def parse_settings(text: str) -> dict:
    def grab(pattern: str) -> str:
        m = re.search(pattern, text, re.M)
        if not m:
            raise ValueError(f"PAGE-SETTINGS.txt is missing {pattern!r}")
        return m.group(1).strip()
    return {
        "url": grab(r"^Full URL:\s*(\S+)"),
        "title_tag": grab(r"^Title tag(?: \(\d+ chars\))?:\s*(.+)$"),
        "meta_description": grab(r"^Meta description(?: \(\d+ chars\))?:\s*(.+)$"),
        "h1": grab(r"^H1:\s*(.+)$"),
        "slug": grab(r"^URL slug:\s*(\S+)"),
    }


def build_markdown_page(entry: dict, src: Source) -> tuple[str, dict]:
    """Approved page that arrives as finished Markdown (<root>/<folder>.md): the wording is kept as is.

    The file must start with the H1 and carry a 'Canonical page: <url>' line that matches the manifest.
    """
    slug = entry["slug"]
    text = src.read_file(f"{entry['folder']}.md")
    url = entry["canonical_url"]
    if not url.startswith(f"https://{GROUP_HOST}/"):
        raise ValueError(f"{slug}: canonical must be on {GROUP_HOST}, got {url}")
    first = text.splitlines()[0]
    if not first.startswith("# "):
        raise ValueError(f"{slug}: first line {first!r} is not an H1")
    if f"Canonical page: {url}" not in text:
        raise ValueError(f"{slug}: source has no 'Canonical page: {url}' line")
    md = text.rstrip("\n") + f"\n\nThis page also lives on our main site: [{url}]({url})\n"
    meta = {
        "slug": slug,
        "title": first[2:].strip(),
        "audience_query": entry["audience_query"],
        "dealer_keys": list(entry["dealer_keys"]),
        "canonical_url": url,
        "kind": entry.get("kind", "answer"),
        "batch": entry["batch"],
        "generated": entry.get("generated", GENERATED),
    }
    problems = check_text(slug, md, tuple(entry["dealer_keys"]))
    if problems:
        raise ValueError("house-rule gate failed:\n  " + "\n  ".join(problems))
    return md, meta


def build_page(entry: dict, src: Source) -> tuple[str, dict]:
    if entry.get("format") == "markdown":
        return build_markdown_page(entry, src)
    folder = entry["folder"]
    st = parse_settings(src.read(folder, "PAGE-SETTINGS.txt"))
    body_md = html_to_markdown(src.read(folder, "PASTE-BODY.html"))
    slug = st["slug"]
    if slug != entry["slug"]:
        raise ValueError(f"{folder}: manifest slug {entry['slug']} != settings slug {slug}")
    url = st["url"]
    if not url.startswith(f"https://{GROUP_HOST}/"):
        raise ValueError(f"{slug}: canonical must be on {GROUP_HOST}, got {url}")
    first = body_md.splitlines()[0]
    if first != f"# {st['h1']}":
        raise ValueError(f"{slug}: first line {first!r} is not the H1 {st['h1']!r}")
    md = body_md.rstrip("\n") + f"\n\nThis page also lives on our main site: [{url}]({url})\n"
    meta = {
        "slug": slug,
        "title": st["h1"],
        "audience_query": entry["audience_query"],
        "dealer_keys": list(entry["dealer_keys"]),
        "canonical_url": url,
        "title_tag": st["title_tag"],
        "meta_description": st["meta_description"],
        "kind": entry.get("kind", "answer"),
        "batch": entry["batch"],
        "generated": GENERATED,
    }
    problems = check_text(slug, md + " " + st["meta_description"] + " " + st["title_tag"], tuple(entry["dealer_keys"]))
    if problems:
        raise ValueError("house-rule gate failed:\n  " + "\n  ".join(problems))
    return md, meta


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def cmd_build(args) -> int:
    manifest = load_manifest()
    roots: dict[str, Source] = {}
    for spec in args.root:
        name, _, path = spec.partition("=")
        roots[name] = Source(path)
    out = Path(args.out) if args.out else ANSWER_DIR
    out.mkdir(parents=True, exist_ok=True)
    built = 0
    for entry in manifest["pages"]:
        if args.batch and entry["batch"] not in args.batch:
            continue
        if entry["root"] not in roots:
            sys.exit(f"missing --root {entry['root']}=<dir-or-zip> (needed by {entry['slug']})")
        md, meta = build_page(entry, roots[entry["root"]])
        (out / f"{entry['slug']}.md").write_text(md, encoding="utf-8")
        (out / f"{entry['slug']}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"built {entry['batch']:>8}  {entry['slug']}  hosts={','.join(entry['dealer_keys'])}")
        built += 1
    print(f"{built} pages written to {out}")
    return 0


def cmd_add(args) -> int:
    manifest = load_manifest()
    slug = args.folder
    if any(p["slug"] == slug for p in manifest["pages"]):
        sys.exit(f"{slug} is already in the manifest")
    kind = "town" if slug.startswith("car-dealer-near-") else "answer"
    if kind == "town" and not args.town:
        sys.exit("--town is required for a town page")
    query = args.audience_query or f"Is there a Toyota and Chevrolet dealer near {args.town}, Iowa?"
    manifest["pages"].append({
        "slug": slug, "folder": args.folder, "root": args.root_name, "batch": args.batch, "kind": kind,
        "dealer_keys": args.dealer_key or ["motorinnautogroup"], "audience_query": query,
    })
    MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"added {slug} to {MANIFEST.name} (batch {args.batch}); now run build")
    return 0


def mirror_files() -> list[Path]:
    files: list[Path] = []
    for d in CONTENT_DIRS:
        files += sorted(d.rglob("*.md"))
    return files


def cmd_check(_args) -> int:
    problems: list[str] = []
    keys: dict[str, tuple[str, ...]] = {}
    for meta_path in ANSWER_DIR.glob("*.json"):
        keys[meta_path.stem] = tuple(json.loads(meta_path.read_text(encoding="utf-8")).get("dealer_keys", ()))
    files = mirror_files()
    for f in files:
        problems += check_text(str(f.relative_to(REPO)), f.read_text(encoding="utf-8"), keys.get(f.stem, ()) if f.parent == ANSWER_DIR else ())
    print(f"checked {len(files)} mirror files")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--root", action="append", default=[], help="name=<dir or zip> (names used in the manifest)")
    b.add_argument("--batch", action="append", help="only these batches")
    b.add_argument("--out", help="output dir (default answer_pages/)")
    b.set_defaults(fn=cmd_build)
    a = sub.add_parser("add")
    a.add_argument("--batch", required=True)
    a.add_argument("--root-name", required=True)
    a.add_argument("--folder", required=True, help="page folder name = url slug")
    a.add_argument("--town")
    a.add_argument("--audience-query")
    a.add_argument("--dealer-key", action="append")
    a.set_defaults(fn=cmd_add)
    c = sub.add_parser("check")
    c.set_defaults(fn=cmd_check)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
