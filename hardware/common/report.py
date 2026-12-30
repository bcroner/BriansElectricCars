# SPDX-License-Identifier: AGPL-3.0-or-later
"""Small shared helper: collect checks, print them, and keep tables in documents current."""
from __future__ import annotations

import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BEGIN, END = "<!-- results: written by {} -->", "<!-- end of results -->"


class Report:
    def __init__(self, title: str):
        self.title, self.rows, self.extra = title, [], []

    def limit(self, what: str, value: float, limit: float, unit: str, sense: str = "max", fmt: str = ",.0f") -> bool:
        """Record a check: value must be at most ("max") or at least ("min") the limit."""
        ok = value <= limit if sense == "max" else value >= limit
        self.rows.append((what, f"{value:{fmt}} {unit}".strip(),
                          f"{'at most' if sense == 'max' else 'at least'} {limit:{fmt}} {unit}".strip(), ok))
        return ok

    def table(self, head: list[str], rows: list[list]) -> None:
        self.extra.append((head, rows))

    @property
    def ok(self) -> bool:
        return all(r[3] for r in self.rows)

    def markdown(self) -> str:
        out = ["| check | result | requirement | met |", "|---|---:|---:|---|"]
        out += [f"| {a} | {b} | {c} | {'yes' if ok else '**NO**'} |" for a, b, c, ok in self.rows]
        for head, rows in self.extra:
            out += ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
        return "\n".join(out)

    def finish(self, script: str, doc: str, mode: str | None) -> int:
        """Print the results. mode "write" refreshes the document, "check" fails if it is out of date."""
        text = self.markdown()
        print(f"# {self.title}\n{text}")
        begin = BEGIN.format(script)
        path = os.path.join(ROOT, doc)
        if mode in ("write", "check"):
            with open(path, encoding="utf-8") as f:
                old = f.read()
            head, rest = old.split(begin)
            new = f"{head}{begin}\n\n{text}\n\n{END}{rest.split(END, 1)[1]}"
            if mode == "write":
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
            elif new != old:
                print(f"error: {doc} is out of date; run python3 {script} --write")
                return 1
        return 0 if self.ok else 1
