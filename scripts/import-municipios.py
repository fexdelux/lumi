#!/usr/bin/env python3

import csv
import sqlite3
import unicodedata
import os

from pathlib import Path
from zoneinfo import ZoneInfo


BASE = Path.home() / "lumi/data"

SOURCE = BASE / "import"
DATABASE = BASE / "municipios.db"
TEMPORARY = BASE / "municipios.db.tmp"


def normalize(value):

    value = unicodedata.normalize(
        "NFKD", value
    )

    return "".join(
        char for char in value
        if not unicodedata.combining(char)
    ).casefold()


def create_schema(db):

    db.executescript("""
        CREATE TABLE estados (
            codigo_uf INTEGER PRIMARY KEY,
            uf TEXT NOT NULL UNIQUE,
            nome TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            regiao TEXT NOT NULL
        );

        CREATE TABLE municipios (
            codigo_ibge INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            nome_busca TEXT NOT NULL,

            latitude REAL NOT NULL
                CHECK(latitude BETWEEN -90 AND 90),

            longitude REAL NOT NULL
                CHECK(longitude BETWEEN -180 AND 180),

            capital INTEGER NOT NULL
                CHECK(capital IN (0, 1)),

            codigo_uf INTEGER NOT NULL,
            siafi_id TEXT,
            ddd TEXT,
            fuso_horario TEXT NOT NULL,

            FOREIGN KEY (codigo_uf)
                REFERENCES estados(codigo_uf)
        );

        CREATE INDEX idx_municipios_uf_nome
            ON municipios(codigo_uf, nome_busca);

        CREATE INDEX idx_municipios_nome
            ON municipios(nome_busca);
    """)


def import_states(db):

    count = 0

    with (SOURCE / "estados.csv").open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        for row in csv.DictReader(file):

            db.execute("""
                INSERT INTO estados VALUES (
                    ?, ?, ?, ?, ?, ?
                )
            """, (
                int(row["codigo_uf"]),
                row["uf"],
                row["nome"],
                float(row["latitude"]),
                float(row["longitude"]),
                row["regiao"]
            ))

            count += 1

    return count


def import_cities(db):

    count = 0

    with (SOURCE / "municipios.csv").open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        for row in csv.DictReader(file):

            timezone = row["fuso_horario"]

            ZoneInfo(timezone)

            db.execute("""
                INSERT INTO municipios VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                int(row["codigo_ibge"]),
                row["nome"],
                normalize(row["nome"]),
                float(row["latitude"]),
                float(row["longitude"]),
                int(row["capital"]),
                int(row["codigo_uf"]),
                row["siafi_id"],
                row["ddd"],
                timezone
            ))

            count += 1

    return count


def main():

    TEMPORARY.unlink(missing_ok=True)

    db = sqlite3.connect(TEMPORARY)

    try:

        db.execute("PRAGMA foreign_keys = ON")

        create_schema(db)

        states = import_states(db)
        cities = import_cities(db)

        if states != 27 or cities < 5500:

            raise RuntimeError(
                "Quantidade de registros inesperada"
            )

        integrity = db.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(integrity)

        if db.execute(
            "PRAGMA foreign_key_check"
        ).fetchone():

            raise RuntimeError(
                "Falha de integridade referencial"
            )

        db.commit()

    finally:
        db.close()

    os.replace(TEMPORARY, DATABASE)

    print(f"Estados: {states}")
    print(f"Municipios: {cities}")
    print("Integridade: OK")
    print(f"Banco: {DATABASE}")
    print(
        f"Tamanho: "
        f"{DATABASE.stat().st_size / 1024:.2f} KiB"
    )


if __name__ == "__main__":
    main()
