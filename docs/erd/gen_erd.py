#!/usr/bin/env python3
"""Vẽ ERD từ CSDL đã chạy `alembic upgrade head` (đọc thẳng danh mục hệ thống của PostgreSQL).

Cách chạy (cần Graphviz `dot` và psycopg):
    export DATABASE_URL=postgresql://user:pass@localhost:5432/vehicle_db
    python docs/erd/gen_erd.py            # ghi docs/erd/erd.png và docs/erd/erd.svg
Đổi schema (migration mới) thì chạy lại để ảnh luôn khớp CSDL.
"""
import os
import pathlib
import subprocess
import sys

import psycopg

OUT = pathlib.Path(__file__).resolve().parent
URL = os.environ.get("DATABASE_URL", "postgresql://vehicle_app:change_me@localhost:5432/vehicle_db")

# Nhóm bảng theo nghiệp vụ: (tên nhóm, màu tiêu đề, màu nền, danh sách bảng)
GROUPS = [
    ("Người dùng và danh mục", "#4a6fa5", "#eef3fa", ["roles", "insurers", "users", "vehicle_types", "violation_types", "cameras"]),
    ("Xe, chủ sở hữu và hồ sơ", "#3f8f6b", "#eef7f2", ["vehicles", "ownership_history", "registration_requests", "vehicle_status_history", "attachments"]),
    ("Vi phạm và nộp phạt", "#b5651d", "#fbf2e8", ["violations", "payments"]),
    ("Bảo hiểm", "#8a4f9e", "#f6eefa", ["insurance_products", "insurance_policies", "policy_payments", "insurance_claims"]),
    ("Hệ thống", "#666666", "#f2f2f2", ["audit_log"]),
]
SHORT = {"timestamp with time zone": "timestamptz", "character varying": "varchar", "integer": "int",
         "boolean": "bool", "double precision": "float8"}


def short_type(t):
    for k, v in SHORT.items():
        t = t.replace(k, v)
    return t


def load(cur):
    cur.execute("select relname from pg_class where relnamespace='public'::regnamespace and relkind='r' and relname<>'alembic_version'")
    tables = {r[0]: {"cols": [], "pk": set(), "fk": {}} for r in cur.fetchall()}
    for t, d in tables.items():
        cur.execute("""select a.attname, format_type(a.atttypid,a.atttypmod), a.attnotnull from pg_attribute a
                       where a.attrelid=%s::regclass and a.attnum>0 and not a.attisdropped order by a.attnum""", (t,))
        d["cols"] = cur.fetchall()
        cur.execute("""select a.attname from pg_index i join pg_attribute a on a.attrelid=i.indrelid and a.attnum=any(i.indkey)
                       where i.indrelid=%s::regclass and i.indisprimary""", (t,))
        d["pk"] = {r[0] for r in cur.fetchall()}
    edges = []
    cur.execute("""select con.conrelid::regclass::text, a.attname, con.confrelid::regclass::text, fa.attname, a.attnotnull
                   from pg_constraint con
                   join pg_attribute a  on a.attrelid=con.conrelid  and a.attnum=con.conkey[1]
                   join pg_attribute fa on fa.attrelid=con.confrelid and fa.attnum=con.confkey[1]
                   where con.contype='f' and con.connamespace='public'::regnamespace order by 1,2""")
    for child, ccol, parent, pcol, nn in cur.fetchall():
        tables[child]["fk"][ccol] = (parent, pcol)
        edges.append((child, ccol, parent, pcol, nn))
    return tables, edges


def dot_source(tables, edges, version):
    color = {}
    for _, head, bg, names in GROUPS:
        for n in names:
            color[n] = (head, bg)
    missing = set(tables) - set(color)
    assert not missing, f"Bảng chưa xếp vào nhóm nào trong GROUPS: {sorted(missing)}"
    L = ['digraph erd {',
         '  graph [rankdir=LR, fontname="DejaVu Sans", fontsize=22, nodesep=0.5, ranksep=2.2, splines=spline, pad=0.4, bgcolor=white, '
         f'labelloc=t, label="ERD hệ thống quản lý phương tiện giao thông ({len(tables)} bảng, Alembic {version})\\n"];',
         '  node [shape=plain, fontname="DejaVu Sans", fontsize=11];',
         '  edge [fontname="DejaVu Sans", arrowsize=0.9, penwidth=1.2];']
    for gname, head, bg, names in GROUPS:
        for n in names:
            if n not in tables:
                continue
            d = tables[n]
            rows = [f'<TR><TD COLSPAN="2" BGCOLOR="{head}"><FONT COLOR="white" POINT-SIZE="13"><B> {n} </B></FONT></TD></TR>']
            for col, typ, nn in d["cols"]:
                tag = "PK" if col in d["pk"] else ("FK" if col in d["fk"] else "")
                name = f"<B>{col}</B>" if col in d["pk"] else (f"<I>{col}</I>" if col in d["fk"] else col)
                badge = f'<FONT COLOR="{head}" POINT-SIZE="9"><B>{tag}</B></FONT>' if tag else ""
                rows.append(f'<TR><TD ALIGN="LEFT" PORT="{col}" BGCOLOR="{bg}"> {badge} {name} </TD>'
                            f'<TD ALIGN="RIGHT" BGCOLOR="{bg}"><FONT COLOR="#555555" POINT-SIZE="9"> {short_type(typ)}{"" if nn else " ?"} </FONT></TD></TR>')
            L.append(f'  {n} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2" COLOR="{head}">{"".join(rows)}</TABLE>>];')
    for child, ccol, parent, pcol, nn in edges:
        head = color[child][0]
        L.append(f'  {child}:"{ccol}" -> {parent}:"{pcol}" [color="{head}", dir=both, arrowtail=crow, '
                 f'arrowhead={"teetee" if nn else "teeodot"}];')
    L.append('  legend [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#999999">'
             '<TR><TD ALIGN="LEFT"><B>Chú giải</B></TD></TR>' + ''.join(f'<TR><TD ALIGN="LEFT"><FONT COLOR="{h}">&#9632;</FONT> {g}</TD></TR>' for g, h, _, _ in GROUPS) +
             '<TR><TD ALIGN="LEFT"><B>PK</B> khóa chính &nbsp; <I>FK</I> khóa ngoại &nbsp; <FONT COLOR="#666666">?</FONT> cho phép NULL</TD></TR>'
             '<TR><TD ALIGN="LEFT">Đầu chân chim = phía "nhiều"; đầu gạch = phía "một" (có vòng tròn nếu không bắt buộc)</TD></TR>'
             '<TR><TD ALIGN="LEFT">View <I>v_vehicle_overview</I> không phải bảng nên không vẽ ở đây</TD></TR></TABLE>>];')
    L.append('}')
    return "\n".join(L)


def main():
    with psycopg.connect(URL) as conn, conn.cursor() as cur:
        cur.execute("select version_num from alembic_version")
        version = cur.fetchone()[0]
        tables, edges = load(cur)
    src = dot_source(tables, edges, version)
    (OUT / "erd.dot").write_text(src, encoding="utf-8")
    for fmt, extra in (("png", ["-Gdpi=120"]), ("svg", [])):
        subprocess.run(["dot", f"-T{fmt}", *extra, str(OUT / "erd.dot"), "-o", str(OUT / f"erd.{fmt}")], check=True)
    (OUT / "erd.dot").unlink()
    print(f"OK: {len(tables)} bảng, {len(edges)} khóa ngoại, Alembic {version} -> erd.png, erd.svg")


if __name__ == "__main__":
    sys.exit(main())
