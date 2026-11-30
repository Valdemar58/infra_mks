from contextlib import closing
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlparse

DATABASE = Path(os.environ.get("SEARCH_DATABASE", "/data/places.sqlite"))


def search(database: Path, query: str) -> list[dict[str, object]]:
    tokens = re.findall(r"[^\W_]+", query.casefold().replace("ё", "е"))[:10]
    if len(query.strip()) < 2 or not tokens:
        return []
    expression = " AND ".join(f'"{token}"*' for token in tokens)
    with closing(
        sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    ) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT p.id, p.name, p.kind, p.latitude, p.longitude, p.context, p.population
            FROM lookup JOIN places p ON p.id=lookup.rowid WHERE lookup MATCH ?
            ORDER BY bm25(lookup), coalesce(p.population,0) DESC, p.id LIMIT 30""",
            (expression,),
        ).fetchall()
    return [dict(row) for row in rows]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        request = urlparse(self.path)
        status = 200
        try:
            if request.path == "/health":
                with closing(
                    sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro", uri=True)
                ) as conn:
                    count = conn.execute("SELECT count FROM metadata").fetchone()[0]
                body: object = {"count": count}
            elif request.path == "/search":
                query = parse_qs(request.query).get("q", [""])[0]
                if len(query) > 200:
                    status, body = 400, {"detail": "Слишком длинный запрос"}
                else:
                    body = search(DATABASE, query)
            else:
                status, body = 404, {"detail": "Не найдено"}
        except sqlite3.Error:
            status, body = 503, {"detail": "Поисковый индекс недоступен"}
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
