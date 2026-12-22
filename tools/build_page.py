#!/usr/bin/env python3
"""Erzeugt index.html aus README.md (Deutsch) und README.en.md (Englisch).

Die READMEs sind die einzige Quelle. Nach jeder Änderung an einer README:

    python3 tools/build_page.py          # index.html neu erzeugen
    python3 tools/build_page.py --check  # nur prüfen, ob index.html aktuell ist

Nur Python-Standardbibliothek, keine Zusatzpakete.

Unterstützt genau das Markdown, das in den READMEs vorkommt: Überschriften,
Absätze, Listen, Tabellen, Codeblöcke, Zitate, Trennlinien, **fett**, *kursiv*,
`Code` und [Links](...). Zeilen zwischen <!-- page:skip-start --> und
<!-- page:skip-end --> erscheinen nur auf GitHub, nicht auf der Webseite.
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
SITE = "https://schelter87.github.io/THEA1200-WIFI-Guide/"

LANGS = {
    "de": {
        "file": "README.md",
        "title": "THEA1200 per WLAN ins Internet – Anleitung",
        "desc": "Schritt-für-Schritt-Anleitung: den THEA1200 mit einem ESP32-S3 und MiamiDX "
                "per WLAN ins Internet bringen – mit Firmware-Bau unter Windows, "
                "Workbench-Einrichtung und Fehlersuche.",
        "copy": "Kopieren", "copied": "Kopiert", "copy_fail": "Kopieren nicht möglich",
        "copy_label": "Code kopieren", "copied_live": "In die Zwischenablage kopiert.",
        "table": "Tabelle", "code": "Code", "skip": "Zum Inhalt springen",
        "lang_nav": "Sprache", "back": "Zur Startseite schelter87.github.io",
        "repo": "Quelltext auf GitHub", "license": "MIT-Lizenz",
        "locale": "de_DE",
    },
    "en": {
        "file": "README.en.md",
        "title": "THEA1200 Wi-Fi Internet Guide",
        "desc": "Step-by-step guide: connect the THEA1200 to the internet over Wi-Fi with an "
                "ESP32-S3 and MiamiDX – including the firmware build on Windows, "
                "Workbench setup and troubleshooting.",
        "copy": "Copy", "copied": "Copied", "copy_fail": "Copy not possible",
        "copy_label": "Copy code", "copied_live": "Copied to clipboard.",
        "table": "Table", "code": "Code", "skip": "Skip to content",
        "lang_nav": "Language", "back": "Back to the home page schelter87.github.io",
        "repo": "Source on GitHub", "license": "MIT License",
        "locale": "en_US",
    },
}

REPO_URL = "https://github.com/schelter87/THEA1200-WIFI-Guide"
OG_ALT = "THEA1200 per WLAN ins Internet – Anleitung · THEA1200 Wi-Fi Internet Guide"


# ---------------------------------------------------------------- Markdown

def slugify(text):
    """GitHub-artige Sprungmarke: klein, Satzzeichen weg, Leerzeichen zu '-'."""
    text = re.sub(r"`", "", text)
    text = text.lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def link_target(url, lang):
    """Links aus der README für die Webseite umschreiben."""
    if url.startswith("#"):
        return f"#{lang}-{url[1:]}"
    if url == "README.en.md":
        return "?lang=en"
    if url == "README.md":
        return "?lang=de"
    if url == "LICENSE":
        return f"{REPO_URL}/blob/main/LICENSE"
    if re.match(r"^https?://", url):
        return url
    raise ValueError(f"Unbekanntes Linkziel in {LANGS[lang]['file']}: {url}")


def inline(text, lang):
    """Inline-Markdown in HTML umwandeln (Text wird vorher maskiert)."""
    codes = []

    def keep_code(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = html.escape(text, quote=False)

    def make_link(m):
        label, url = m.group(1), html.unescape(m.group(2))
        href = link_target(url, lang)
        attrs = f'href="{html.escape(href)}"'
        if href.startswith("?lang="):
            other = href.split("=")[1]
            attrs += f' data-lang-link="{other}" hreflang="{other}"'
        return f"<a {attrs}>{label}</a>"

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", make_link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    # nackte Adressen in Tabellen klickbar machen
    text = re.sub(r'(?<!["=>])(https?://[^\s<]+)', r'<a href="\1">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def convert(markdown, lang):
    t = LANGS[lang]
    lines = markdown.splitlines()

    # GitHub-Zeilen entfernen
    kept, skipping = [], False
    for line in lines:
        if line.strip() == "<!-- page:skip-start -->":
            skipping = True
            continue
        if line.strip() == "<!-- page:skip-end -->":
            skipping = False
            continue
        if not skipping:
            kept.append(line)
    lines = kept

    out, i, code_no, table_no = [], 0, 0, 0
    used_ids = set()

    def heading_id(text):
        base = f"{lang}-{slugify(text)}"
        hid, n = base, 1
        while hid in used_ids:
            hid = f"{base}-{n}"
            n += 1
        used_ids.add(hid)
        return hid

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Codeblock
        if stripped.startswith("```"):
            lang_tag = stripped[3:].strip()
            i += 1
            body = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            code_no += 1
            cid = f"{lang}-code-{code_no}"
            cls = f' class="language-{html.escape(lang_tag)}"' if lang_tag else ""
            label = f"{t['code']} ({lang_tag})" if lang_tag else t["code"]
            out.append(
                f'<div class="code">'
                f'<button type="button" class="copy" data-target="{cid}" '
                f'aria-label="{t["copy_label"]}">{t["copy"]}</button>'
                f'<pre data-label="{html.escape(label)}">'
                f'<code id="{cid}"{cls}>{html.escape(chr(10).join(body))}</code></pre></div>'
            )
            continue

        # Überschrift
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            level, text = len(m.group(1)), m.group(2)
            if level == 1 and " · " in text:
                text = text.split(" · ")[0]
            out.append(f'<h{level} id="{heading_id(text)}">{inline(text, lang)}</h{level}>')
            i += 1
            continue

        # Trennlinie
        if re.match(r"^-{3,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Tabelle
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{3,}", lines[i + 1].strip()):
            head = split_row(stripped)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            table_no += 1
            ths = "".join(f'<th scope="col">{inline(c, lang)}</th>' for c in head)
            trs = "".join(
                "<tr>" + "".join(f"<td>{inline(c, lang)}</td>" for c in r) + "</tr>" for r in rows
            )
            out.append(
                f'<div class="table-wrap" role="region" tabindex="0" '
                f'aria-label="{t["table"]} {table_no}"><table><thead><tr>{ths}</tr></thead>'
                f"<tbody>{trs}</tbody></table></div>"
            )
            continue

        # Zitat / Hinweis
        if stripped.startswith(">"):
            parts = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                parts.append(lines[i].strip()[1:].strip())
                i += 1
            text = " ".join(parts)
            cls = "note warn" if text.startswith("⚠️") else "note"
            out.append(f'<aside class="{cls}"><p>{inline(text, lang)}</p></aside>')
            continue

        # Liste
        m = re.match(r"^(\d+\.|-)\s+", stripped)
        if m:
            ordered = m.group(1) != "-"
            items = []
            pattern = r"^\d+\.\s+" if ordered else r"^-\s+"
            while i < len(lines) and re.match(pattern, lines[i].strip()):
                items.append(re.sub(pattern, "", lines[i].strip()))
                i += 1
            tag = "ol" if ordered else "ul"
            lis = "".join(f"<li>{inline(it, lang)}</li>" for it in items)
            out.append(f"<{tag}>{lis}</{tag}>")
            continue

        # Absatz
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "```", ">", "|")) or re.match(r"^(\d+\.|-)\s+", nxt)
                    or re.match(r"^-{3,}$", nxt)):
                break
            para.append(nxt)
            i += 1
        out.append(f"<p>{inline(' '.join(para), lang)}</p>")

    # Sprungmarken prüfen
    html_out = "\n".join(out)
    for target in re.findall(r'href="#([^"]+)"', html_out):
        if target not in used_ids:
            raise ValueError(f"Sprungmarke #{target} in {t['file']} hat kein Ziel.")
    return html_out


# ---------------------------------------------------------------- Seite

CSS = """
@font-face{font-family:"VT323";font-style:normal;font-weight:400;font-display:swap;src:url(fonts/vt323-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Sans";font-style:normal;font-weight:400;font-display:swap;src:url(fonts/ibm-plex-sans-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Sans";font-style:normal;font-weight:500;font-display:swap;src:url(fonts/ibm-plex-sans-latin-500-normal.woff2) format("woff2")}
:root{color-scheme:dark;--bg:#000;--ink:#e9e4d8;--dim:#a8a397;--green:#7dffa0;--line:#2a2a2a;--panel:#0d0d0d;--warn:#ffd27d}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.65 "IBM Plex Sans",system-ui,sans-serif;overflow-x:clip;overflow-wrap:break-word}
a{color:var(--green);text-underline-offset:3px}
a:hover{color:#b6ffc9}
a:focus-visible,button:focus-visible,pre:focus-visible,.table-wrap:focus-visible{outline:3px solid var(--green);outline-offset:3px;border-radius:2px}
.skip{position:absolute;left:12px;top:-60px;background:var(--green);color:#000;padding:8px 14px;font-weight:500;z-index:10}
.skip:focus{top:12px}
.top{max-width:900px;margin:0 auto;padding:22px 20px 10px;display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}
.back{font-family:VT323,monospace;font-size:22px;text-decoration:none}
.back .cur{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.langs{display:flex;gap:6px;margin:0;padding:0;list-style:none}
.langs a{display:inline-block;padding:4px 12px;border:1px solid #6b6b6b;border-radius:3px;color:var(--ink);text-decoration:none;font-family:VT323,monospace;font-size:21px}
.langs a[aria-current="true"]{border-color:var(--green);color:var(--green)}
main{max-width:900px;margin:0 auto;padding:10px 20px 40px}
article+article{margin-top:48px;border-top:1px solid var(--line);padding-top:24px}
.js article+article{margin-top:0;border-top:0;padding-top:0}
.js article[hidden]{display:none}
h1,h2,h3{font-family:VT323,monospace;font-weight:400;line-height:1.15;color:var(--green)}
h1{font-size:44px;margin:28px 0 14px;text-shadow:0 0 12px rgba(125,255,160,.3)}
h2{font-size:34px;margin:44px 0 12px;padding-top:8px;border-top:1px solid var(--line)}
h3{font-size:27px;margin:30px 0 8px;color:var(--ink)}
p,ul,ol{margin:0 0 14px}
li{margin:4px 0}
strong{font-weight:500;color:#fff}
code{font-family:ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace;font-size:.88em;background:#151515;border:1px solid var(--line);border-radius:3px;padding:1px 5px}
.code{position:relative;margin:0 0 16px}
pre{margin:0;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--green);border-radius:3px;padding:14px 16px;padding-top:40px;overflow-x:auto;line-height:1.5}
pre code{background:none;border:0;padding:0;font-size:14.5px;white-space:pre;color:var(--ink)}
.copy{position:absolute;top:6px;right:6px;font:inherit;font-size:14px;line-height:1;padding:7px 12px;background:#111;color:var(--ink);border:1px solid #777;border-radius:3px;cursor:pointer}
.copy:hover{border-color:var(--green);color:var(--green)}
.copy.ok{border-color:var(--green);color:var(--green)}
.nojs .copy{display:none}
.table-wrap{overflow-x:auto;margin:0 0 18px;border:1px solid var(--line);border-radius:3px}
table{border-collapse:collapse;width:100%;font-size:15.5px}
th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid var(--line)}
th{background:#111;font-weight:500;color:#fff}
tr:last-child td{border-bottom:0}
.note{margin:0 0 18px;padding:12px 16px;border:1px solid var(--line);border-left:3px solid var(--green);background:var(--panel);border-radius:3px}
.note.warn{border-left-color:var(--warn)}
.note p{margin:0}
hr{border:0;border-top:1px solid var(--line);margin:32px 0 0}
hr+h2{border-top:0;padding-top:0}
footer{max-width:900px;margin:0 auto;padding:20px;border-top:1px solid var(--line);color:var(--dim);font-size:14px}
footer a{color:var(--ink)}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(max-width:600px){body{font-size:16px}h1{font-size:36px}h2{font-size:29px}h3{font-size:24px}th,td{padding:7px 9px}table{font-size:14.5px}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}html{scroll-behavior:auto}}
@media print{
  :root{color-scheme:light}
  body{background:#fff;color:#000;font-size:11pt}
  .skip,.top,.copy,footer .no-print{display:none!important}
  h1,h2,h3,strong,th{color:#000;text-shadow:none}
  a{color:#000}
  main a[href^="http"]::after{content:" (" attr(href) ")";font-size:9pt;word-break:break-all}
  pre,.note,.table-wrap{background:#fff;border-color:#999;overflow:visible}
  pre code{white-space:pre-wrap;color:#000}
  code{background:#f2f2f2;border-color:#ccc;color:#000}
  th{background:#eee}
  h2,h3{break-after:avoid}
  pre,table,.note{break-inside:avoid}
}
""".strip()

JS = r"""
(function(){
  var d=document, root=d.documentElement;
  root.classList.remove('nojs'); root.classList.add('js');
  var TEXT=%TEXT%;
  var arts={de:d.getElementById('lang-de'),en:d.getElementById('lang-en')};
  var live=d.getElementById('live');
  function setLang(lang,push){
    if(!arts[lang]) lang='de';
    arts.de.hidden=(lang!=='de'); arts.en.hidden=(lang!=='en');
    root.lang=lang; d.title=TEXT[lang].title;
    var links=d.querySelectorAll('[data-lang-link]');
    for(var i=0;i<links.length;i++){
      var on=links[i].getAttribute('data-lang-link')===lang && links[i].closest('.langs');
      if(links[i].closest('.langs')) links[i].setAttribute('aria-current',on?'true':'false');
    }
    if(typeof markScrollers==='function') setTimeout(markScrollers,0);
    if(push){
      var url=location.pathname+(lang==='en'?'?lang=en':'');
      try{history.replaceState(null,'',url);}catch(e){}
    }
  }
  function initialLang(){
    var h=location.hash.slice(1);
    if(h.indexOf('en-')===0) return 'en';
    if(h.indexOf('de-')===0) return 'de';
    return /(?:^|[?&])lang=en(?:&|$)/.test(location.search)?'en':'de';
  }
  setLang(initialLang(),false);
  if(location.hash){var t=d.getElementById(location.hash.slice(1)); if(t) t.scrollIntoView();}
  window.addEventListener('hashchange',function(){
    var h=location.hash.slice(1), lang=h.indexOf('en-')===0?'en':(h.indexOf('de-')===0?'de':null);
    if(lang&&root.lang!==lang){ setLang(lang,false); var t=d.getElementById(h); if(t) t.scrollIntoView(); }
  });
  d.addEventListener('click',function(ev){
    var a=ev.target.closest('[data-lang-link]');
    if(a){
      ev.preventDefault();
      var lang=a.getAttribute('data-lang-link');
      setLang(lang,true);
      var h=arts[lang].querySelector('h1'); if(h){h.setAttribute('tabindex','-1'); h.focus();}
      window.scrollTo(0,0);
      return;
    }
    var b=ev.target.closest('.copy');
    if(b){
      var code=d.getElementById(b.getAttribute('data-target'));
      var lang=b.closest('article').id==='lang-en'?'en':'de';
      var done=function(ok){
        b.textContent=ok?TEXT[lang].copied:TEXT[lang].fail;
        b.classList.toggle('ok',ok);
        live.textContent='';
        setTimeout(function(){live.textContent=ok?TEXT[lang].live:TEXT[lang].fail;},60);
        setTimeout(function(){b.textContent=TEXT[lang].copy;b.classList.remove('ok');},2000);
      };
      var text=code.textContent;
      if(navigator.clipboard&&window.isSecureContext){
        navigator.clipboard.writeText(text).then(function(){done(true);},function(){done(fallback(text));});
      } else done(fallback(text));
    }
  });
  function markScrollers(){
    var pres=d.querySelectorAll('pre[data-label]');
    for(var i=0;i<pres.length;i++){
      var p=pres[i];
      if(p.scrollWidth>p.clientWidth+1){
        p.setAttribute('tabindex','0'); p.setAttribute('role','region'); p.setAttribute('aria-label',p.getAttribute('data-label'));
      } else { p.removeAttribute('tabindex'); p.removeAttribute('role'); p.removeAttribute('aria-label'); }
    }
  }
  markScrollers();
  var rt; window.addEventListener('resize',function(){clearTimeout(rt); rt=setTimeout(markScrollers,150);});
  function fallback(text){
    var ta=d.createElement('textarea'); ta.value=text; ta.setAttribute('readonly','');
    ta.style.position='fixed'; ta.style.opacity='0'; d.body.appendChild(ta); ta.select();
    var ok=false; try{ok=d.execCommand('copy');}catch(e){} d.body.removeChild(ta); return ok;
  }
})();
""".strip()


def build():
    bodies = {}
    for lang, t in LANGS.items():
        src = (ROOT / t["file"]).read_text(encoding="utf-8")
        bodies[lang] = convert(src, lang)

    import json
    text = {lang: {"title": f"{t['title']} · schelter87", "copy": t["copy"], "copied": t["copied"],
                   "fail": t["copy_fail"], "live": t["copied_live"]} for lang, t in LANGS.items()}
    js = JS.replace("%TEXT%", json.dumps(text, ensure_ascii=False))
    de, en = LANGS["de"], LANGS["en"]

    return f"""<!DOCTYPE html>
<!-- Diese Datei wird von tools/build_page.py aus README.md und README.en.md erzeugt. Nicht von Hand bearbeiten. -->
<html lang="de" class="nojs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(de['title'])} · schelter87</title>
<meta name="description" content="{html.escape(de['desc'])}">
<link rel="canonical" href="{SITE}">
<link rel="alternate" hreflang="de" href="{SITE}">
<link rel="alternate" hreflang="en" href="{SITE}?lang=en">
<link rel="alternate" hreflang="x-default" href="{SITE}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="schelter87">
<meta property="og:title" content="{html.escape(de['title'])}">
<meta property="og:description" content="{html.escape(de['desc'])}">
<meta property="og:url" content="{SITE}">
<meta property="og:locale" content="{de['locale']}">
<meta property="og:locale:alternate" content="{en['locale']}">
<meta property="og:image" content="{SITE}og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/png">
<meta property="og:image:alt" content="{html.escape(OG_ALT)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}og-image.png">
<meta name="twitter:image:alt" content="{html.escape(OG_ALT)}">
<meta name="twitter:title" content="{html.escape(de['title'])}">
<meta name="twitter:description" content="{html.escape(de['desc'])}">
<meta name="color-scheme" content="dark">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="preload" href="fonts/vt323-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>
{CSS}
</style>
</head>
<body>
<a class="skip" href="#inhalt">{de['skip']} · {en['skip']}</a>
<header class="top">
  <a class="back" href="https://schelter87.github.io/" aria-label="{de['back']}"><span aria-hidden="true">← schelter87.github.io<span class="cur">_</span></span></a>
  <nav aria-label="{de['lang_nav']} / {en['lang_nav']}">
    <ul class="langs">
      <li><a href="?lang=de" data-lang-link="de" hreflang="de" lang="de" aria-current="true">Deutsch</a></li>
      <li><a href="?lang=en" data-lang-link="en" hreflang="en" lang="en" aria-current="false">English</a></li>
    </ul>
  </nav>
</header>
<main id="inhalt">
<article id="lang-de" lang="de">
{bodies['de']}
</article>
<article id="lang-en" lang="en">
{bodies['en']}
</article>
</main>
<footer>
  <p>© 2026 schelter87 · <a href="{REPO_URL}">{de['repo']} / {en['repo']}</a> · <a href="{REPO_URL}/blob/main/LICENSE">{de['license']} / {en['license']}</a></p>
</footer>
<div id="live" class="sr-only" aria-live="polite"></div>
<script>
{js}
</script>
</body>
</html>
"""


def main():
    page = build()
    if "--check" in sys.argv:
        current = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
        if current != page:
            print("index.html ist NICHT aktuell. Bitte ausführen: python3 tools/build_page.py")
            return 1
        print("index.html ist aktuell.")
        return 0
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    print(f"index.html erzeugt ({len(page):,} Zeichen).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
