"""Tests for the SEO desk answer pages (town pages + AEO answers) and their generator."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

import server
from vehicle_pages import load_answer_pages, markdown_to_html

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import seo_desk_pages as gen  # noqa: E402

GROUP = {"Host": "ai.motorinnautogroup.com"}
CHEVY = {"Host": "ai.motorinnofcarroll.com"}
TOYOTA = {"Host": "ai.motorinntoyotaofcarroll.com"}
TOWNS = ["jefferson", "denison", "harlan", "perry", "audubon",
         "fort-dodge", "panora", "sac-city", "manning", "storm-lake",
         "coon-rapids", "atlantic"]  # 01a + 01b (owner approved 01b on 2026-12-07)
TOWN_SLUGS = [f"car-dealer-near-{t}-iowa" for t in TOWNS]
AEO_SLUGS = [
    "check-engine-light-jefferson-iowa",
    "toyota-warranty-repair-fort-dodge-iowa",
    "used-cars-under-15000-fort-dodge-iowa",
    "winter-tires-carroll-iowa",
]
EXTRA_SLUGS = [  # batch 02-03, owner approved 2026-12-07
    "car-service-jefferson-iowa", "car-service-audubon-iowa", "car-service-denison-iowa",
    "car-service-harlan-iowa", "car-service-sac-city-iowa", "car-service-perry-iowa",
    "car-service-panora-iowa", "buy-from-carroll-des-moines-area",
]
P12_PAGES = {  # owner approved 2026-12-09: slug -> group-site page it defers to
    "why-buy-used-ia": "https://www.motorinnautogroup.com/why-buy-used-ia",
    "customer-reviews": "https://www.motorinnautogroup.com/customer-reviews.aspx",
}
NOT_YET: list[str] = []  # next town batch goes here until the owner approves it


def all_mirror_files() -> list[Path]:
    return gen.mirror_files()


class MirrorHouseRules(unittest.TestCase):
    """Every mirror page: one phone number, one founding year, no banned wording."""

    def test_files_found(self) -> None:
        self.assertGreaterEqual(len(all_mirror_files()), 20)

    def test_only_the_main_phone_appears(self) -> None:
        for f in all_mirror_files():
            text = f.read_text(encoding="utf-8")
            for m in gen.PHONE_RE.finditer(text):
                self.assertIn(re.sub(r"\D", "", m.group(0)), ("7127925000", "17127925000"), f"{f.name}: {m.group(0)}")

    def test_founding_year_is_1937_wherever_one_appears(self) -> None:
        for f in all_mirror_files():
            for m in gen.founding_claims(f.read_text(encoding="utf-8")):
                self.assertEqual(m.group(1), "1937", f"{f.name}: {m.group(0)}")

    def test_no_banned_wording(self) -> None:
        for f in all_mirror_files():
            self.assertEqual(gen.BANNED_RE.findall(f.read_text(encoding="utf-8")), [], f.name)

    def test_gate_catches_problems(self) -> None:
        self.assertTrue(gen.check_text("x", "Call 712-513-1068 today"))
        self.assertTrue(gen.check_text("x", "Locally owned since 1946"))
        self.assertTrue(gen.check_text("x", "The dealership has been family-owned since 1946."))
        self.assertEqual(gen.check_text("x", "The town itself was founded in 1869, and gypsum mining took off."), [])
        self.assertTrue(gen.check_text("x", "The town is nice. We were founded in 1950."))
        self.assertEqual(gen.check_text("x", "Since 1929 the town has also been home to a bottling company."), [])
        self.assertTrue(gen.check_text("x", "Since 1929 we have served the town."))
        self.assertTrue(gen.check_text("x", "Our most popular model, hurry in"))
        self.assertTrue(gen.check_text("x", "tel:+15155551212"))
        self.assertEqual(gen.check_text("x", "Call 712-792-5000. Family owned since 1937. Census 2020."), [])

    def test_whole_gate_passes(self) -> None:
        self.assertEqual(gen.cmd_check(None), 0)


class SeoDeskPageData(unittest.TestCase):
    def setUp(self) -> None:
        pages, _ = load_answer_pages()
        self.pages = {p.slug: p for p in pages}

    def test_all_nine_pages_present_with_canonical_on_group_site(self) -> None:
        for slug in TOWN_SLUGS + AEO_SLUGS + EXTRA_SLUGS:
            page = self.pages[slug]
            self.assertEqual(page.canonical_url, f"https://www.motorinnautogroup.com/{slug}")
            self.assertIn(page.canonical_url, page.body)
            self.assertTrue(page.body.startswith("# "))
            self.assertIn("motorinnautogroup", page.dealer_keys)

    def test_town_pages_are_group_host_only(self) -> None:
        for slug in TOWN_SLUGS:
            self.assertEqual(self.pages[slug].dealer_keys, ("motorinnautogroup",), slug)

    def test_town_pages_say_since_1937_and_main_phone(self) -> None:
        for slug in TOWN_SLUGS[:10]:  # 01a + 01b all state the founding year; later pages may omit it
            body = self.pages[slug].body
            self.assertIn("since 1937", body)
            self.assertIn("712-792-5000", body)

    def test_toyota_only_page_stays_off_the_chevy_host(self) -> None:
        self.assertNotIn("motorinnchevy", self.pages["toyota-warranty-repair-fort-dodge-iowa"].dealer_keys)

    def test_next_batch_not_added_yet(self) -> None:
        for t in NOT_YET:
            self.assertNotIn(f"car-dealer-near-{t}-iowa", self.pages)

    def test_manifest_matches_pages(self) -> None:
        manifest = json.loads(gen.MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(sorted(p["slug"] for p in manifest["pages"]), sorted(TOWN_SLUGS + AEO_SLUGS + EXTRA_SLUGS + list(P12_PAGES)))
        for entry in manifest["pages"]:
            self.assertEqual(tuple(entry["dealer_keys"]), self.pages[entry["slug"]].dealer_keys)


class P12GuideAndReviews(unittest.TestCase):
    """Used-car guide and dated Google review summary: group mirror only, canonical on the www site."""

    def setUp(self) -> None:
        server.app.config.update(TESTING=True)
        self.client = server.app.test_client()

    def test_group_host_serves_both_with_canonical_link(self) -> None:
        for slug, url in P12_PAGES.items():
            r = self.client.get(f"/answers/{slug}.md", headers=GROUP)
            self.assertEqual(r.status_code, 200, slug)
            self.assertIn(f'<{url}>; rel="canonical"', r.headers["Link"])
            h = self.client.get(f"/answers/{slug}.html", headers=GROUP)
            self.assertEqual(h.status_code, 200, slug)
            self.assertIn(f'<link rel="canonical" href="{url}">', h.get_data(as_text=True))

    def test_brand_hosts_404(self) -> None:
        for host in (CHEVY, TOYOTA):
            for slug in P12_PAGES:
                for ext in (".md", ".html", ""):
                    self.assertEqual(self.client.get(f"/answers/{slug}{ext}", headers=host).status_code, 404, slug)

    def test_content_rules(self) -> None:
        for slug in P12_PAGES:
            text = self.client.get(f"/answers/{slug}.md", headers=GROUP).get_data(as_text=True)
            phones = {re.sub(r"\D", "", m.group(0)) for m in gen.PHONE_RE.finditer(text)}
            self.assertLessEqual(phones, {"7127925000"}, slug)
            for banned in ("Spirit Lake", "ToyotaCare"):
                self.assertNotIn(banned, text, slug)
        guide = self.client.get("/answers/why-buy-used-ia.md", headers=GROUP).get_data(as_text=True)
        self.assertIn("$180", guide)
        reviews = self.client.get("/answers/customer-reviews.md", headers=GROUP).get_data(as_text=True)
        self.assertIn("December 7, 2026", reviews)

    def test_reviews_table_renders_as_html_table(self) -> None:
        html_page = self.client.get("/answers/customer-reviews.html", headers=GROUP).get_data(as_text=True)
        self.assertIn("<table>", html_page)
        self.assertEqual(html_page.count("<tr>"), 3)
        self.assertNotIn("|---|", html_page)

    def test_group_llms_files_point_to_both_pages(self) -> None:
        for name in ("llms.txt", "llms-full.txt"):
            text = (ROOT / "content" / "motorinnautogroup" / name).read_text(encoding="utf-8")
            for slug in P12_PAGES:
                self.assertIn(f"https://ai.motorinnautogroup.com/answers/{slug}.md", text, name)
        for site in ("motorinnofcarroll", "motorinntoyotaofcarroll"):
            for name in ("llms.txt", "llms-full.txt"):
                text = (ROOT / "content" / site / name).read_text(encoding="utf-8")
                for slug in P12_PAGES:
                    self.assertNotIn(f"/answers/{slug}", text)

    def test_markdown_page_builder_checks_canonical_line(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.md").write_text("# T\n\nNo canonical line. Call 712-792-5000.\n", encoding="utf-8")
            entry = {"slug": "x", "folder": "x", "batch": "t", "audience_query": "q", "dealer_keys": ["motorinnautogroup"],
                     "canonical_url": "https://www.motorinnautogroup.com/x"}
            with self.assertRaises(ValueError):
                gen.build_markdown_page(entry, gen.Source(d))


class SeoDeskPageRoutes(unittest.TestCase):
    def setUp(self) -> None:
        server.app.config.update(TESTING=True)
        self.client = server.app.test_client()

    def test_markdown_route_has_group_site_canonical(self) -> None:
        for slug in TOWN_SLUGS + AEO_SLUGS + EXTRA_SLUGS:
            r = self.client.get(f"/answers/{slug}.md", headers=GROUP)
            self.assertEqual(r.status_code, 200, slug)
            self.assertIn(f'<https://www.motorinnautogroup.com/{slug}>; rel="canonical"', r.headers["Link"])

    def test_html_route_has_canonical_tag_and_header(self) -> None:
        r = self.client.get("/answers/car-dealer-near-jefferson-iowa.html", headers=GROUP)
        self.assertEqual(r.status_code, 200)
        body = r.get_data(as_text=True)
        self.assertIn('<link rel="canonical" href="https://www.motorinnautogroup.com/car-dealer-near-jefferson-iowa">', body)
        self.assertIn('rel="canonical"', r.headers["Link"])
        self.assertIn("<ol>", body)  # the three driving steps
        self.assertEqual(body.count("<h1>"), 1)

    def test_town_pages_404_on_brand_hosts(self) -> None:
        for host in (CHEVY, TOYOTA):
            for slug in TOWN_SLUGS:
                self.assertEqual(self.client.get(f"/answers/{slug}.md", headers=host).status_code, 404, slug)

    def test_index_and_sitemap_list_town_pages_on_group_host_only(self) -> None:
        index = self.client.get("/answers", headers=GROUP).get_data(as_text=True)
        sitemap = self.client.get("/sitemap.xml", headers=GROUP).get_data(as_text=True)
        for slug in TOWN_SLUGS:
            self.assertIn(f"/answers/{slug}.md", index)
            self.assertIn(f"https://ai.motorinnautogroup.com/answers/{slug}<", sitemap)
        for host in (CHEVY, TOYOTA):
            self.assertNotIn("car-dealer-near", self.client.get("/answers", headers=host).get_data(as_text=True))
            self.assertNotIn("car-dealer-near", self.client.get("/sitemap.xml", headers=host).get_data(as_text=True))

    def test_pages_without_canonical_keep_the_mirror_canonical(self) -> None:
        r = self.client.get("/answers/bad-credit-car-financing-carroll.md", headers=GROUP)
        self.assertIn("ai.motorinnautogroup.com/answers/bad-credit-car-financing-carroll", r.headers["Link"])


class GeneratorUnit(unittest.TestCase):
    def test_html_to_markdown(self) -> None:
        html_in = (
            '<div id="customContent"><h1>Title</h1><p class="larger">Hi <strong>there</strong>, call '
            '<a href="tel:+17127925000">712-792-5000</a> or see <a href="https://x.test/a?b=1&amp;c=2">this</a>.</p>'
            "<h2>Steps</h2><ol><li>One</li><li>Two</li></ol><ul><li>A</li></ul></div>"
            '<div id="customSidebar"><h3>Side</h3><p>skip me</p></div>'
        )
        md = gen.html_to_markdown(html_in)
        self.assertEqual(
            md,
            "# Title\n\nHi **there**, call 712-792-5000 or see [this](https://x.test/a?b=1&c=2).\n\n## Steps\n\n1. One\n2. Two\n\n- A\n",
        )

    def test_settings_parser(self) -> None:
        st = gen.parse_settings(
            "URL slug: abc\nFull URL: https://www.motorinnautogroup.com/abc\nTitle tag (5 chars): T | M\n"
            "Meta description (9 chars): Desc 712-792-5000\nH1: Abc\n"
        )
        self.assertEqual((st["slug"], st["h1"], st["title_tag"]), ("abc", "Abc", "T | M"))

    def test_markdown_to_html_ordered_list(self) -> None:
        out = markdown_to_html("# T\n\n1. a\n2. b\n\n- c\n", "T", "Motor Inn", canonical="https://x.test/")
        self.assertIn("<ol><li>a</li><li>b</li></ol>", out.replace("\n", ""))
        self.assertIn('<link rel="canonical" href="https://x.test/">', out)


if __name__ == "__main__":
    unittest.main()
