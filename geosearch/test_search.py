from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from index import build
from server import search


class SearchTests(unittest.TestCase):
    def test_index_search_and_failed_refresh(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.osm"
            target = root / "places.sqlite"
            source.write_text(
                """<osm version="0.6">
                <node id="1" lat="58" lon="56"><tag k="place" v="city"/><tag k="name" v="Березовый"/><tag k="addr:region" v="Пермский край"/></node>
                <node id="2" lat="59" lon="57"><tag k="place" v="hamlet"/><tag k="name" v="Берёзовый"/><tag k="population" v="10"/></node>
                <node id="3" lat="60" lon="58"><tag k="place" v="suburb"/><tag k="name" v="Березовый район"/></node>
            </osm>""",
                encoding="utf-8",
            )
            build(source, target)
            self.assertEqual(len(search(target, "берез")), 2)
            self.assertEqual(search(target, "берез перм")[0]["id"], 1)
            self.assertEqual(search(target, "берез перм")[0]["population"], None)
            self.assertEqual(search(target, chr(34) + " OR *"), [])
            self.assertEqual(search(target, "б"), [])
            source.write_text('<osm version="0.6"></osm>')
            with self.assertRaises(ValueError):
                build(source, target)
            self.assertEqual(len(search(target, "берез")), 2)


if __name__ == "__main__":
    unittest.main()
