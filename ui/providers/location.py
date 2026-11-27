import sqlite3
import unicodedata

from pathlib import Path
from contextlib import closing


DATABASE = Path.home() / "lumi/data/municipios.db"


class LocationProvider:

    def connect(self):

        db = sqlite3.connect(
            DATABASE.as_uri() + "?mode=ro",
            uri=True,
            timeout=2
        )

        db.row_factory = sqlite3.Row

        return db

    def normalize(self, value):

        value = unicodedata.normalize(
            "NFKD", value
        )

        return "".join(
            char for char in value
            if not unicodedata.combining(char)
        ).casefold()

    def states(self):

        with closing(self.connect()) as db:

            rows = db.execute("""
                SELECT
                    codigo_uf,
                    uf,
                    nome,
                    regiao
                FROM estados
                ORDER BY uf
            """).fetchall()

            return [dict(row) for row in rows]

    def cities(
        self,
        codigo_uf,
        page=0,
        limit=5,
        search=""
    ):

        limit = max(1, min(100, int(limit)))
        page = max(0, int(page))

        query = self.normalize(search)

        query = (
            query.replace("\\", "\\\\")
                 .replace("%", "\\%")
                 .replace("_", "\\_")
        )

        pattern = f"{query}%"

        with closing(self.connect()) as db:

            total = db.execute("""
                SELECT COUNT(*)
                FROM municipios
                WHERE codigo_uf = ?
                AND nome_busca LIKE ? ESCAPE '\\'
            """, (
                codigo_uf,
                pattern
            )).fetchone()[0]

            rows = db.execute("""
                SELECT
                    codigo_ibge,
                    nome,
                    capital
                FROM municipios
                WHERE codigo_uf = ?
                AND nome_busca LIKE ? ESCAPE '\\'
                ORDER BY nome_busca, codigo_ibge
                LIMIT ? OFFSET ?
            """, (
                codigo_uf,
                pattern,
                limit,
                page * limit
            )).fetchall()

            return {
                "items": [
                    dict(row) for row in rows
                ],
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (
                    total + limit - 1
                ) // limit
            }

    def city(self, codigo_ibge):

        with closing(self.connect()) as db:

            row = db.execute("""
                SELECT
                    m.codigo_ibge,
                    m.nome,
                    m.latitude,
                    m.longitude,
                    m.capital,
                    m.ddd,
                    m.siafi_id,
                    m.fuso_horario AS timezone,
                    e.codigo_uf,
                    e.uf,
                    e.nome AS estado,
                    e.regiao
                FROM municipios m
                JOIN estados e
                    ON e.codigo_uf = m.codigo_uf
                WHERE m.codigo_ibge = ?
            """, (
                codigo_ibge,
            )).fetchone()

            return dict(row) if row else None
