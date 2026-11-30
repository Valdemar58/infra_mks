import argparse
import json
import os
from pathlib import Path
import re
import sqlite3

import osmium

TYPES = {"city", "town", "village", "hamlet", "isolated_dwelling"}


def normalize(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", value.casefold().replace("ё", "е")))


def build(source: Path, target: Path) -> None:
    temporary = target.with_suffix(".building.sqlite")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary.unlink(missing_ok=True)
    conn = sqlite3.connect(temporary)
    conn.executescript("""
        CREATE TABLE places (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
            latitude REAL NOT NULL, longitude REAL NOT NULL, context TEXT NOT NULL,
            population INTEGER, search TEXT NOT NULL);
        CREATE VIRTUAL TABLE lookup USING fts5(search, content='places', content_rowid='id');
    """)

    class Reader(osmium.SimpleHandler):
        def node(self, node: osmium.osm.Node) -> None:
            tags = dict(node.tags)
            if tags.get("place") not in TYPES or not node.location.valid():
                return
            name = tags.get("name:ru") or tags.get("name")
            if not name:
                return
            context = " · ".join(
                dict.fromkeys(
                    tags[k]
                    for k in ("addr:region", "addr:district", "addr:subdistrict")
                    if tags.get(k)
                )
            )
            population = (
                tags.get("population", "").replace(" ", "").replace("\u00a0", "")
            )
            search = normalize(
                " ".join(
                    [name, tags.get("name", ""), tags.get("alt_name", ""), context]
                )
            )
            conn.execute(
                "INSERT INTO places VALUES (?,?,?,?,?,?,?,?)",
                (
                    node.id,
                    name,
                    tags["place"],
                    node.location.lat,
                    node.location.lon,
                    context,
                    int(population) if population.isdigit() else None,
                    search,
                ),
            )

    try:
        Reader().apply_file(str(source), filters=[osmium.filter.KeyFilter("place")])
        conn.execute("INSERT INTO lookup(lookup) VALUES ('rebuild')")
        conn.execute(
            "CREATE TABLE metadata (source TEXT, source_bytes INTEGER, count INTEGER)"
        )
        count = conn.execute("SELECT count(*) FROM places").fetchone()[0]
        if not count:
            raise ValueError("В PBF нет населенных пунктов")
        conn.execute(
            "INSERT INTO metadata VALUES (?,?,?)",
            (source.name, source.stat().st_size, count),
        )
        conn.commit()
        print(json.dumps({"count": count, "bytes": temporary.stat().st_size}))
    finally:
        conn.close()
    os.replace(temporary, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    build(args.source, args.target)
