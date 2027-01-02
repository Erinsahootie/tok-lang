#!/usr/bin/env python3
# Minimal markdown -> EPUB3 renderer (stdlib only), companion to render_pdf.py.
# Splits into one XHTML file per part (#) / chapter (##) outside code fences.
import html, pathlib, re, sys, uuid, zipfile

src_path, out_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
lines = src_path.read_text(encoding="utf-8").splitlines()

def inline(s):
    # protect code spans first
    parts = re.split(r"(`[^`]+`)", s)
    out = []
    for p in parts:
        if len(p) > 1 and p.startswith("`") and p.endswith("`"):
            out.append("<code>" + html.escape(p[1:-1]) + "</code>")
            continue
        p = html.escape(p)
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', p)
        p = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", p)
        out.append(p)
    return "".join(out)

def plain(s):
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.replace("**", "").replace("`", "").replace("*", "").strip()

# ---- split into sections -------------------------------------------------
sections = []  # (level, title, [lines])
cur = None
in_code = False
for raw in lines:
    if raw.lstrip().startswith("```"):
        in_code = not in_code
    m = None if in_code else re.match(r"^(#{1,2})\s+(.*)$", raw)
    if m:
        cur = [len(m.group(1)), plain(m.group(2)), []]
        sections.append(cur)
    elif cur is not None:
        cur[2].append(raw)
if not sections:
    sys.exit("no headings found")

# ---- markdown -> XHTML body ----------------------------------------------
def body_html(sec_lines):
    out, para, code, lst, table = [], [], None, None, None
    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>"); para.clear()
    def flush_list():
        nonlocal lst
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
            lst = None
    def flush_table():
        nonlocal table
        if table:
            rows = [r for r in table if not re.match(r"^\|[\s:|-]+\|$", r)]
            trs = []
            for i, r in enumerate(rows):
                cells = [c.strip() for c in r.strip().strip("|").split("|")]
                tag = "th" if i == 0 else "td"
                trs.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells) + "</tr>")
            out.append("<table>" + "".join(trs) + "</table>")
            table = None
    for raw in sec_lines:
        line = raw.rstrip()
        if line.lstrip().startswith("```"):
            flush_para(); flush_list(); flush_table()
            if code is None:
                code = []
            else:
                out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
                code = None
            continue
        if code is not None:
            code.append(line[2:] if line.startswith('  ') else line); continue
        if not line.strip():
            flush_para(); flush_list(); flush_table(); continue
        if line.strip() == "---":
            flush_para(); flush_list(); flush_table(); out.append("<hr/>"); continue
        m = re.match(r"^(#{3,6})\s+(.*)$", line)
        if m:
            flush_para(); flush_list(); flush_table()
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>"); continue
        if line.lstrip().startswith("|"):
            flush_para(); flush_list()
            table = table or []; table.append(line.strip()); continue
        flush_table()
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        m2 = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if m or m2:
            flush_para()
            tag = "ul" if m else "ol"
            if lst and lst[0] != tag:
                flush_list()
            lst = lst or (tag, [])
            lst[1].append((m or m2).group(1)); continue
        if lst and line.startswith(("  ", "\t")):  # list continuation
            lst[1][-1] += " " + line.strip(); continue
        flush_list()
        if line.startswith("> "):
            flush_para(); out.append(f"<blockquote><p>{inline(line[2:])}</p></blockquote>"); continue
        para.append(line.strip())
    flush_para(); flush_list(); flush_table()
    if code is not None:
        out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
    return "\n".join(out)

CSS = """body{font-family:serif;line-height:1.5;margin:5%}
h1{font-size:1.8em;line-height:1.2}h2{font-size:1.5em}h3{font-size:1.25em}h4{font-size:1.1em}
pre{background:#f4f4f4;border:1px solid #ddd;padding:.6em;overflow-x:auto;font-size:.85em;line-height:1.35}
code{font-family:monospace}table{border-collapse:collapse;font-size:.9em}
th,td{border:1px solid #bbb;padding:.3em .5em;text-align:left}
.cover{text-align:center;margin-top:20%}.cover .sub{font-style:italic}
"""

title = sections[0][1]
uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "tok-lang/" + title))
files = []  # (id, href, title, level, xhtml)
for i, (lvl, sec_title, sec_lines) in enumerate(sections):
    href = f"sec{i:03d}.xhtml"
    tag = "h1" if lvl == 1 else "h2"
    xhtml = f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{html.escape(sec_title)}</title>
<link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><{tag}>{html.escape(sec_title)}</{tag}>
{body_html(sec_lines)}
</body></html>
"""
    files.append((f"s{i}", href, sec_title, lvl, xhtml))

# nav: parts (#) with chapters (##) nested under them
nav_items, open_part = [], False
for fid, href, sec_title, lvl, _ in files:
    link = f'<a href="{href}">{html.escape(sec_title)}</a>'
    if lvl == 1:
        if open_part:
            nav_items.append("</ol></li>")
        nav_items.append(f"<li>{link}<ol>")
        open_part = True
    else:
        nav_items.append(f"<li>{link}</li>")
if open_part:
    nav_items.append("</ol></li>")
nav = f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Contents</title></head><body>
<nav epub:type="toc"><h1>Contents</h1><ol>
{''.join(nav_items)}
</ol></nav></body></html>
"""

ncx_points = "".join(
    f'<navPoint id="n{i}" playOrder="{i+1}"><navLabel><text>{html.escape(t)}</text></navLabel>'
    f'<content src="{href}"/></navPoint>'
    for i, (_, href, t, _, _) in enumerate(files))
ncx = f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
<head><meta name="dtb:uid" content="{uid}"/></head>
<docTitle><text>{html.escape(title)}</text></docTitle>
<navMap>{ncx_points}</navMap></ncx>
"""

manifest = "".join(
    f'<item id="{fid}" href="{href}" media-type="application/xhtml+xml"/>'
    for fid, href, _, _, _ in files)
spine = "".join(f'<itemref idref="{fid}"/>' for fid, _, _, _, _ in files)
opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">{uid}</dc:identifier>
<dc:title>{html.escape(title)}</dc:title>
<dc:language>en</dc:language>
<dc:creator>Tok project</dc:creator>
<dc:rights>GPL-3.0-or-later</dc:rights>
<dc:description>Tok version 0.8.0: a token-lean systems language designed for an AI author, taught for a human reader. Saving tokens, tok-tools, tok-ui, and promises (math proofing for security).</dc:description>
<meta property="dcterms:modified">2026-12-31T00:00:00Z</meta>
</metadata>
<manifest>
<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
<item id="css" href="style.css" media-type="text/css"/>
{manifest}
</manifest>
<spine toc="ncx">{spine}</spine>
</package>
"""

container = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
"""

with zipfile.ZipFile(out_path, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip",
               compress_type=zipfile.ZIP_STORED)
    for name, data in [("META-INF/container.xml", container),
                       ("OEBPS/content.opf", opf),
                       ("OEBPS/nav.xhtml", nav),
                       ("OEBPS/toc.ncx", ncx),
                       ("OEBPS/style.css", CSS)]:
        z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    for _, href, _, _, xhtml in files:
        z.writestr("OEBPS/" + href, xhtml, compress_type=zipfile.ZIP_DEFLATED)

print("sections", len(files), "bytes", out_path.stat().st_size)
