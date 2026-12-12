#!/usr/bin/env python3

import requests
from bs4 import BeautifulSoup

BASE = "https://absite.ru/crossw/"

def fetch(url):
    r = requests.get(url, timeout=20)
    # Use the charset declared by the server when available; only fall back
    # to apparent_encoding when requests couldn't determine it (otherwise the
    # heuristic can misdetect Russian text as, e.g., MacRoman and corrupt it).
    if not r.encoding or r.encoding == "ISO-8859-1":
        r.encoding = r.apparent_encoding
    return r.text


# --------------------------------
# Extract answers
# --------------------------------
def extract_answers(main_html):
    soup = BeautifulSoup(main_html, "html.parser")
    ans = soup.find("div", {"id": "ans"})
    if not ans:
        return "<p>Ответы не найдены.</p>"

    # keep visible
    ans.attrs.pop("style", None)

    # remove scripts, links, buttons
    for t in ans.find_all(["script", "a", "button"]):
        t.decompose()

    return str(ans)


# --------------------------------
# Extract crossword IMAGE and CLUES from print-version page
# --------------------------------
def extract_print_data(print_html):
    soup = BeautifulSoup(print_html, "html.parser")

    # remove junk
    for t in soup.find_all(["script", "a", "button", "style"]):
        t.decompose()
    for sp in soup.find_all("div", class_=["grid-spacer-left", "grid-spacer-right"]):
        sp.decompose()

    # image
    img = soup.find("img")
    if img:
        src = img.get("src", "")
        if not src.startswith("http"):
            src = BASE + src.lstrip("/")
        img["src"] = src
        img_html = f'<div class="crossword-image">{img}</div>'
    else:
        img_html = "<p>Изображение не найдено.</p>"

    # clues: absite print pages place horizontal clues in #cr-pl and vertical clues in #cr-pr
    pl = soup.find("div", {"id": "cr-pl"})
    pr = soup.find("div", {"id": "cr-pr"})

    if pl or pr:
        parts = []
        if pl:
            parts.append(str(pl))
        if pr:
            parts.append(str(pr))
        clues_html = f'<div class="clues-container">{"".join(parts)}</div>'
    else:
        clues = soup.find("div", {"id": "clues"})
        clues_html = str(clues) if clues else "<p>Вопросы не найдены.</p>"

    return img_html, clues_html


#<title>Кроссворд {cid}</title>

# --------------------------------
# Build output HTML
# --------------------------------
def build_html(cid, img, clues, answers):
    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>

<style>
/* Reset body and margins for printing */
body {{
    font-family: sans-serif;
    margin: 0;
    padding: 0.5cm; /* small margin */
    display: flex;
    flex-direction: column;
    min-height: 100vh;
}}

/* Page wrapper for a single crossword */
.crossword-page {{
    display: flex;
    flex-direction: column;
    height: 100vh;  /* full page height for print */
    padding: 0.5cm;
    box-sizing: border-box;
}}

/* Image container */
.crossword-image {{
    display: flex;
    justify-content: center;
    margin-bottom: 0.5cm;
}}

/* Crossword image size */
.crossword-image img {{
    width: 55%;       /* roughly half A4 */
    max-width: none;
    height: auto;
}}

/* Clues */
.block {{
    margin-top: 0.03cm;
}}

.clues-container {{
    display: flex;
    gap: 1.5cm;
    justify-content: space-between;
}}

#cr-pl, #cr-pr {{
    flex: 1;
    font-size: 10pt;
    line-height: 1.35;
}}

@media (max-width: 600px) {{
    .clues-container {{
        flex-direction: column;
        gap: 0.5cm;
    }}
}}

/* Answers pinned to bottom */
.answers-block {{
    margin-top: auto;
}}

@media print {{
    body {{
        margin: 0;
        padding: 0.2cm;        /* minimal print margin */
        font-family: sans-serif;
        font-size: 11pt;
        line-height: 1.2;
    }}

    .crossword-page {{
        display: flex;
        flex-direction: column;
        height: 27.7cm;        /* A4 height minus margins */
        width: 19cm;           /* A4 width minus margins */
        page-break-after: always;
        box-sizing: border-box;
    }}

    /* Image at top with almost no whitespace above */
    .crossword-image {{
        display: flex;
        justify-content: center;
        margin: 0;             /* remove top and bottom margins */
        padding-top: 0;        /* remove padding above */
    }}

    .crossword-image img {{
        width: 15cm;           /* grow larger, almost half page width */
        height: auto;
        max-height: 13cm;      /* limit so clues + answers fit below */
        margin: 0;             /* remove default spacing */
    }}

    .clues-block {{
        flex: 1 1 auto;        /* fill remaining space */
        overflow: hidden;      /* prevent pushing answers */
        margin: 0.2cm 0;       /* small spacing around clues */
    }}

    .clues-container {{
        display: flex;
        gap: 0.8cm;
        justify-content: space-between;
    }}

    #cr-pl, #cr-pr {{
        flex: 1;
        font-size: 9pt;
        line-height: 1.25;
    }}

    .answers-block {{
        flex-shrink: 0;        /* stick to bottom */
        margin-top: auto;
    }}

    h1, h2 {{
        margin: 0.1cm 0;       /* minimal header spacing */
    }}

    p, b, div {{
        margin: 0;
        padding: 0;
    }}
}}

</style>

</head>
<body>

<div class="block">
<h2>Кроссворд {cid}</h2>
{img}
</div>

<div class="block clues-block">
<h2>Вопросы</h2>
{clues}
</div>

<div class="block answers-block">
<h2>Ответы</h2>
{answers}
</div>

</body>
</html>
"""

#<h1>Кроссворд {cid}</h1>

# --------------------------------
# MAIN FUNCTION
# --------------------------------
def export_crossword(cid):
    main_html = fetch(f"{BASE}{cid}.html")

    # find print link
    soup = BeautifulSoup(main_html, "html.parser")
    a = soup.find("a", string=lambda s: s and "Версия" in s)
    if a:
        href = a.get("href")
        print_url = href if href.startswith("http") else BASE + href.lstrip("/")
    else:
        print_url = f"{BASE}{cid}_pic.html"

    print_html = fetch(print_url)

    img, clues = extract_print_data(print_html)
    answers = extract_answers(main_html)

    final = build_html(cid, img, clues, answers)
    outname = f"crossword_{cid}.html"
    outpath = f"output/{outname}"

    with open(outpath, "w", encoding="utf-8") as f:
        f.write(final)

    print("Saved:", outpath)


# --------------------------------
# CLI entry point
# --------------------------------
def print_help():
    print("absite_crossword_export.py — Export crosswords from absite.ru to print-ready HTML files")
    print()
    print("Usage:")
    print("  ./absite_crossword_export.py <cid>                   Export a single crossword")
    print("  ./absite_crossword_export.py <start> <end>           Export a range of crosswords")
    print("  ./absite_crossword_export.py --help                  Show this help message")
    print()
    print("  Or with python3:")
    print("  python3 absite_crossword_export.py <cid>")
    print("  python3 absite_crossword_export.py <start> <end>")
    print()
    print("Arguments:")
    print("  cid       Crossword ID (integer) — the number from the crossword URL on absite.ru")
    print("  start     First crossword ID in the range (inclusive)")
    print("  end       Last crossword ID in the range (inclusive)")
    print()
    print("Output:")
    print("  HTML files are saved to the 'output/' directory as 'crossword_<cid>.html'")
    print()
    print("Examples:")
    print("  ./absite_crossword_export.py 5000")
    print("  ./absite_crossword_export.py 5000 5100")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2 or sys.argv[1] in ("--help", "-h"):
        print_help()
        sys.exit(1)

    if len(sys.argv) == 2:
        # Single crossword
        cid = int(sys.argv[1])
        export_crossword(cid)
    else:
        # Range: start to end (inclusive)
        start = int(sys.argv[1])
        end = int(sys.argv[2])
        for cid in range(start, end + 1):
            export_crossword(cid)
