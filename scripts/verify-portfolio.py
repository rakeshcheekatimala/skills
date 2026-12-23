"""Check that the public portfolio has published the expected skills catalog."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

CATALOG = Path(__file__).resolve().parents[1] / "catalog.json"
SITE = "https://www.rakeshcheekatimala.space"
SOURCE = "https://github.com/rakeshcheekatimala/skills/blob/main/"


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = set()
        self.canonical = None
        self.heading = []
        self.text = []
        self.heading_open = False
        self.hidden = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.add(attrs.get("href"))
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        elif tag == "h1":
            self.heading_open = True
        elif tag in ("script", "style"):
            self.hidden = True

    def handle_endtag(self, tag):
        if tag == "h1":
            self.heading_open = False
        elif tag in ("script", "style"):
            self.hidden = False

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)
        if self.heading_open:
            self.heading.append(data)


def load_page(origin, path):
    with urlopen(origin + path, timeout=15) as response:
        return Page(response.read().decode("utf-8"))


def check_skill(origin, skill):
    path = f"/skills/{skill['slug']}"
    try:
        page = load_page(origin, path)
    except OSError as error:
        return [f"{path}: {error}"]
    expected_links = [SOURCE + skill["skillPath"]]
    if skill.get("guidePath"):
        expected_links.append(SOURCE + skill["guidePath"])
    if skill.get("demoPath"):
        expected_links.append("/demos/visual-tutor-agent-skills.html" if skill["slug"] == "visual-tutor"
                              else SOURCE + skill["demoPath"])
    gaps = [f"missing link {link}" for link in expected_links if link not in page.links]
    if "".join(page.heading).strip() != skill["displayName"]:
        gaps.append("wrong page heading")
    if skill["installCommand"] not in " ".join("".join(page.text).split()):
        gaps.append("missing install command")
    if page.canonical != SITE + path:
        gaps.append(f"wrong canonical URL ({page.canonical})")
    return [f"{path}: {gap}" for gap in gaps]


def verify(skills, origin):
    try:
        index = load_page(origin, "/skills")
    except OSError as error:
        return [f"/skills: {error}"]
    expected_paths = {f"/skills/{skill['slug']}" for skill in skills}
    actual_paths = {link for link in index.links if link and link.startswith("/skills/")}
    gaps = [f"/skills: unexpected link {path}" for path in sorted(actual_paths - expected_paths)]
    gaps.extend(f"/skills: missing link {path}" for path in sorted(expected_paths - actual_paths))
    if index.canonical != SITE + "/skills":
        gaps.append(f"/skills: wrong canonical URL ({index.canonical})")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for skill_gaps in pool.map(lambda skill: check_skill(origin, skill), skills):
            gaps.extend(skill_gaps)
    return gaps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-seconds", type=int, default=0, help="Allow time for cache refresh")
    parser.add_argument("--origin", default=SITE, help="Preview origin to check instead of production")
    args = parser.parse_args()
    skills = json.loads(CATALOG.read_text(encoding="utf-8"))["skills"]
    deadline = time.monotonic() + args.wait_seconds
    while True:
        gaps = verify(skills, args.origin.rstrip("/"))
        if not gaps:
            print(f"PASS: /skills and all {len(skills)} skill pages match the publication checks.")
            return 0
        for gap in gaps:
            print(gap, flush=True)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return 1
        print("Waiting for the public catalog to refresh.", flush=True)
        time.sleep(min(30, remaining))


if __name__ == "__main__":
    sys.exit(main())
