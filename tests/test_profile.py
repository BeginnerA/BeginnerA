from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


class ProfileAssetTests(unittest.TestCase):
    def test_profile_images_are_self_hosted_and_exist(self):
        readme = README.read_text(encoding="utf-8")
        sources = re.findall(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", readme, re.IGNORECASE)
        sources += re.findall(r"!\[[^\]]*\]\(([^)\s]+)", readme)

        self.assertTrue(sources, "The profile should include visual assets")
        for source in sources:
            with self.subTest(source=source):
                parsed = urlparse(source)
                self.assertFalse(parsed.scheme, f"Image must be repository-hosted: {source}")
                self.assertFalse(parsed.netloc, f"Image must be repository-hosted: {source}")
                self.assertTrue((ROOT / unquote(parsed.path)).is_file(), f"Missing image: {source}")


class ProfileSvgTests(unittest.TestCase):
    def test_svg_assets_are_accessible_and_safe(self):
        assets = sorted((ROOT / "assets").glob("*.svg"))
        self.assertGreaterEqual(len(assets), 5, "Expected hero, three project and activity artwork")
        namespace = "{http://www.w3.org/2000/svg}"

        for asset in assets:
            with self.subTest(asset=asset.name):
                source = asset.read_text(encoding="utf-8")
                self.assertNotIn("<!DOCTYPE", source.upper())
                self.assertNotIn("<!ENTITY", source.upper())
                root = ET.fromstring(source)
                self.assertEqual(root.tag, f"{namespace}svg")
                self.assertTrue(root.attrib.get("viewBox"), "SVG needs a responsive viewBox")
                self.assertIsNotNone(root.find(f"{namespace}title"), "SVG needs an accessible title")
                description = root.find(f"{namespace}desc")
                self.assertIsNotNone(description, "SVG needs an accessible description")
                self.assertTrue((description.text or "").strip(), "SVG description cannot be empty")

                for element in root.iter():
                    self.assertFalse(element.tag.endswith("script"), "SVG cannot contain scripts")
                    for attribute, value in element.attrib.items():
                        self.assertFalse(attribute.lower().startswith("on"), "SVG cannot contain event handlers")
                        if attribute.lower().endswith("href"):
                            self.assertFalse(value.startswith(("http:", "https:", "//")), "SVG cannot load external resources")


class ProfileLinkTests(unittest.TestCase):
    def test_profile_routes_to_real_projects_and_blog(self):
        readme = README.read_text(encoding="utf-8")
        links = re.findall(r"\[[^\]]+\]\(([^)\s]+)", readme)
        links += re.findall(r"<a\b[^>]*\bhref=[\"']([^\"']+)[\"']", readme, re.IGNORECASE)
        expected = {
            "https://github.com/BeginnerA/pixel-2d",
            "https://github.com/BeginnerA/agencys-content-studio",
            "https://github.com/BeginnerA/agencys-deploy",
            "https://blog.csdn.net/qq_39035773",
        }
        self.assertTrue(expected.issubset(set(links)), f"Missing destinations: {sorted(expected - set(links))}")


if __name__ == "__main__":
    unittest.main()
