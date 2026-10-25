"""Converte i documenti per l'organista da Markdown a PDF (A4) tramite Edge/Chrome headless.

Uso: python strumenti/md2pdf.py INGRESSO.md USCITA.pdf

Gestisce solo il Markdown usato in docs/organista: titoli, paragrafi, elenchi
puntati e numerati (anche annidati), tabelle, citazioni, righe orizzontali,
grassetto, corsivo e codice. Non serve installare nulla.

Autore: Andrea Ballarin
"""
import html
import os
import re
import subprocess
import sys
import tempfile

BROWSER = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

CSS = """
@page { size: A4; margin: 16mm 16mm 18mm 16mm;
        @bottom-center { content: counter(page) " / " counter(pages); font: 9pt 'Segoe UI', Arial; color: #777; } }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 22pt; margin: 0 0 2pt; color: #1b3a5c; }
h1 + p { color: #555; margin-top: 0; }
h2 { font-size: 16pt; color: #1b3a5c; border-bottom: 1.5pt solid #1b3a5c; padding-bottom: 2pt; margin-top: 16pt; break-after: avoid; }
h3 { font-size: 13.5pt; margin-top: 12pt; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; break-inside: auto; }
tr { break-inside: avoid; }
th, td { border: 0.75pt solid #999; padding: 4pt 6pt; vertical-align: top; text-align: left; }
th { background: #e8edf3; }
blockquote { border-left: 4pt solid #c0392b; background: #fbeeec; margin: 8pt 0; padding: 5pt 10pt; }
blockquote p { margin: 2pt 0; }
hr { border: none; border-top: 0.75pt solid #bbb; margin: 12pt 0; }
ul, ol { margin: 4pt 0 8pt; padding-left: 20pt; }
li { margin: 2pt 0; }
code { font-family: Consolas, monospace; font-size: 11pt; }
"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def celle(riga):
    return [c.strip() for c in riga.strip().strip("|").split("|")]


def converti(md):
    righe = md.splitlines()
    out, i = [], 0
    while i < len(righe):
        r = righe[i]
        if not r.strip():
            i += 1
        elif r.startswith("#"):
            liv = len(r) - len(r.lstrip("#"))
            out.append("<h%d>%s</h%d>" % (liv, inline(r[liv:].strip()), liv))
            i += 1
        elif r.strip() == "---":
            out.append("<hr>")
            i += 1
        elif r.startswith("|"):
            blocco = []
            while i < len(righe) and righe[i].startswith("|"):
                blocco.append(righe[i])
                i += 1
            testa, corpo = celle(blocco[0]), [celle(b) for b in blocco[2:]]
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (
                "".join("<th>%s</th>" % inline(c) for c in testa),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r_) for r_ in corpo)))
        elif r.startswith(">"):
            blocco = []
            while i < len(righe) and righe[i].startswith(">"):
                blocco.append(righe[i].lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(blocco)))
        elif re.match(r"^\s*([-*]|\d+\.)\s", r):
            i = elenco(righe, i, out)
        else:
            blocco = []
            while i < len(righe) and righe[i].strip() and not re.match(r"^(#|\||>|---$|\s*([-*]|\d+\.)\s)", righe[i]):
                blocco.append(righe[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(blocco)))
    return "\n".join(out)


def elenco(righe, i, out):
    rientro = len(righe[i]) - len(righe[i].lstrip())
    tag = "ol" if re.match(r"^\s*\d+\.", righe[i]) else "ul"
    out.append("<%s>" % tag)
    while i < len(righe):
        r = righe[i]
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", r)
        if not m or len(m.group(1)) < rientro:
            break
        if len(m.group(1)) > rientro:
            out[-1] = out[-1][:-len("</li>")] if out[-1].endswith("</li>") else out[-1]
            i = elenco(righe, i, out)
            out.append("</li>")
            continue
        out.append("<li>%s</li>" % inline(m.group(3)))
        i += 1
    out.append("</%s>" % tag)
    return i


def main():
    ingresso, uscita = sys.argv[1], os.path.abspath(sys.argv[2])
    with open(ingresso, encoding="utf-8") as f:
        md = f.read()
    titolo = md.splitlines()[0].lstrip("# ").strip()
    pagina = "<!doctype html><html lang='it'><head><meta charset='utf-8'><title>%s</title><style>%s</style></head><body>%s</body></html>" % (
        html.escape(titolo), CSS, converti(md))
    browser = next(b for b in BROWSER if os.path.exists(b))
    with tempfile.TemporaryDirectory() as tmp:
        sorgente = os.path.join(tmp, "doc.html")
        with open(sorgente, "w", encoding="utf-8") as f:
            f.write(pagina)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--user-data-dir=" + os.path.join(tmp, "profilo"),
                        "--print-to-pdf=" + uscita, "file:///" + sorgente.replace("\\", "/")],
                       check=True, timeout=120, capture_output=True)
    print("creato", uscita, os.path.getsize(uscita), "byte")


if __name__ == "__main__":
    main()
