"""pruefe_sql.py -- BAUTEIL.sql gegen echtes SQLite (5. Dezember 2026).

    python werkstatt/test/pruefe_sql.py

Dieselbe Tabelle in SQLite (sqlite3, Standardbibliothek) und im Bauteil,
dieselben 30 Abfragen; das Ergebnis aus SQLite geht als Beleg ins Bauteil,
das nachrechnet - weicht eine Zeile ab, meldet es. Abgedeckt: NULL in
Vergleichen, IN, NOT IN, BETWEEN, LIKE (ohne Gross/Klein wie SQLite),
Aggregate mit NULL, COUNT(DISTINCT), GROUP BY, HAVING, ORDER BY mit NULL,
DISTINCT, LIMIT, Alias. Dazu: was das Bauteil ablehnen muss.
Rueckgabewert 0: alles wie SQLite.
"""
import json
import os
import sqlite3
import subprocess
import sys

TAB = {"name": "M", "spalten": ["id", "name", "abt", "gehalt", "stadt", "bonus"],
       "zeilen": [[1, "Max", "V", 60000, "Berlin", 500], [2, "Anna", "IT", 75000, "München", None],
                  [3, "Peter", "V", 62000, "Berlin", 300], [4, "Lena", "IT", 78000, "Hamburg", 800],
                  [5, "Kai", "L", 52000, None, None], [6, "anton", "V", 58000, "berlin", 300],
                  [7, "Zoe", "IT", 75000, "Wien", 0]]}
ABFRAGEN = [
    "SELECT * FROM M",
    "SELECT name FROM M WHERE stadt <> 'Berlin'",
    "SELECT name FROM M WHERE stadt = NULL",
    "SELECT name FROM M WHERE stadt IS NOT NULL AND bonus IS NULL",
    "SELECT name FROM M WHERE NOT (stadt = 'Berlin' OR bonus > 400)",
    "SELECT name FROM M WHERE stadt IN ('Berlin', 'Wien')",
    "SELECT name FROM M WHERE stadt NOT IN ('Berlin', NULL)",
    "SELECT name FROM M WHERE name LIKE 'a%'",
    "SELECT name FROM M WHERE name LIKE '_e%'",
    "SELECT name FROM M WHERE stadt LIKE 'B%n'",
    "SELECT name FROM M WHERE gehalt BETWEEN 58000 AND 62000",
    "SELECT name FROM M WHERE gehalt NOT BETWEEN 58000 AND 62000",
    "SELECT name FROM M WHERE bonus BETWEEN 0 AND 400",
    "SELECT abt, COUNT(*) AS n FROM M GROUP BY abt ORDER BY n DESC, abt",
    "SELECT abt, COUNT(bonus), SUM(bonus), AVG(bonus), MIN(bonus), MAX(bonus) FROM M GROUP BY abt ORDER BY abt",
    "SELECT COUNT(*), COUNT(stadt), COUNT(DISTINCT stadt), COUNT(DISTINCT gehalt) FROM M",
    "SELECT abt, AVG(gehalt) AS s FROM M GROUP BY abt HAVING AVG(gehalt) > 60000 ORDER BY s",
    "SELECT abt FROM M WHERE gehalt > 55000 GROUP BY abt HAVING COUNT(*) >= 2 ORDER BY abt",
    "SELECT name, bonus FROM M ORDER BY bonus, name",
    "SELECT name, bonus FROM M ORDER BY bonus DESC, name",
    "SELECT name FROM M ORDER BY gehalt DESC LIMIT 3",
    "SELECT DISTINCT abt FROM M ORDER BY abt",
    "SELECT DISTINCT stadt FROM M ORDER BY 1",
    "SELECT name, gehalt FROM M WHERE gehalt >= 75000 ORDER BY gehalt DESC, name ASC",
    "SELECT COUNT(*) FROM M WHERE bonus > 10000",
    "SELECT SUM(bonus) FROM M WHERE bonus IS NULL",
    "SELECT MIN(name), MAX(stadt) FROM M",
    "SELECT name FROM M WHERE id = 3 OR id = 5 AND stadt IS NULL",
    "SELECT stadt, COUNT(*) FROM M GROUP BY stadt ORDER BY stadt",
    "SELECT name AS wer FROM M WHERE gehalt < 60000 ORDER BY wer",
]


HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
import js_pruefen                                             # noqa: E402

ABLEHNEN = ["SELECT * FROM X", "SELECT name FROM M JOIN N", "SELECT name, COUNT(*) FROM M",
            "SELECT name FROM M WHERE COUNT(*) > 1", "DELETE FROM M", "SELECT name FROM M WHERE gehalt =",
            "SELECT 'x FROM M", "SELECT name FROM M WHERE " + "NOT " * 30 + "id = 1",
            "SELECT name FROM M -- Kommentar", "SELECT name FROM M; DROP TABLE M"]


def node(js):
    voll, args, umg = js_pruefen.node_finden()
    r = subprocess.run([voll] + list(args or []) + ["-e", js], capture_output=True, text=True,
                       encoding="utf-8", env=umg)
    return json.loads(r.stdout or "null")


def main():
    wurzel = WURZEL
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE M (id INTEGER, name TEXT, abt TEXT, gehalt INTEGER, stadt TEXT, bonus INTEGER)")
    con.executemany("INSERT INTO M VALUES (?,?,?,?,?,?)", TAB["zeilen"])
    # pruefen liefert keine Ergebnisse - ueber belege vergleichen: SQLite-Ergebnis als Beleg
    fehler = 0
    for s in ABFRAGEN:
        erw = [list(z) for z in con.execute(s).fetchall()]
        js1 = ("global.window={H:{F:{}}};global.location={search:''};require(%s);"
               "console.log(JSON.stringify(window.BAUTEIL.pruefen('sql',{tabellen:[%s],abfragen:[{sql:%s}],"
               "belege:[{abfrage:1,ergebnis:%s}]})));") % (
                   json.dumps(os.path.join(wurzel, "kern", "bauteile.js")), json.dumps(TAB), json.dumps(s),
                   json.dumps(erw))
        f = node(js1)
        ok = f == []
        fehler += not ok
        print(("OK   " if ok else "FEHL ") + s + ("" if ok else "\n     SQLite: %s\n     Bauteil: %s" % (erw, f)))
    print("%d von %d wie SQLite" % (len(ABFRAGEN) - fehler, len(ABFRAGEN)))
    for s in ABLEHNEN:
        f = node(("global.window={H:{F:{}}};global.location={search:''};require(%s);"
                  "console.log(JSON.stringify(window.BAUTEIL.pruefen('sql',{tabellen:[%s],abfragen:[{sql:%s}]})));")
                 % (json.dumps(os.path.join(wurzel, "kern", "bauteile.js")), json.dumps(TAB), json.dumps(s)))
        ok = bool(f)
        fehler += not ok
        print(("OK   abgelehnt: " if ok else "FEHL durchgelassen: ") + s[:70] + ("  -> " + f[0] if f else ""))
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d FEHL" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
