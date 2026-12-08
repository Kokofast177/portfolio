"""Rebuild the resume-backed parts of the site from resume.json.

    python build.py

1. Rewrites the regions of index.html between <!-- resume:NAME --> and
   <!-- /resume:NAME --> (skills, education, experience, awards).
   Everything outside those markers (hero, About, projects, the SkillsUSA
   medals) is hand-written and never touched.
2. Regenerates resume.html and prints it to resume.pdf with Microsoft Edge.

Refuses to build if resume.json contains a phone number, because the site
and its GitHub repo are public.
"""
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PHONE = re.compile(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]\d{4}")
e = html.escape


def card(title, meta=None, body=""):
    m = f'\n      <p class="meta">{e(meta)}</p>' if meta else ""
    return f'    <div class="card">\n      <h3>{e(title)}</h3>{m}{body}\n    </div>'


def site_regions(r):
    chips = []
    for group, names in r["skills"].items():
        for n in names:
            icon = r["icons"].get(n, "")
            mono = icon.startswith("mono:")
            icon = icon.removeprefix("mono:")
            cls = ' class="mono"' if mono else ""
            img = f'<img src="{icon}" alt=""{cls} width="18" height="18">' if icon else ""
            chips.append(f"<li>{img}{e(n + ' (learning)' if group == 'Learning' else n)}</li>")
    certs = "\n".join(
        f'    <div class="cert"><div class="seal">{e(c["seal"])}</div><div><b>{e(c["name"])}</b>'
        f'<small>{e(c["about"])}</small></div></div>'
        for c in r["certifications"])
    skills = ('  <ul class="skills">\n    ' + "".join(chips) + "\n  </ul>\n"
              '  <div class="certs">\n' + certs + "\n  </div>")

    def lst(cards):
        return '  <div class="list">\n' + "\n".join(cards) + "\n  </div>"

    edu = []
    for s in r["education"]:
        meta = " · ".join(p for p in [*s.get("detail", "").split(" | "), s["place"]] if p)
        body = f'\n      <p>{e(s["note"])}</p>' if s.get("note") else ""
        edu.append(card(s["school"], meta, body))

    exp = []
    for x in r["experience"]:
        lis = "".join(f"<li>{e(b)}</li>" for b in x.get("site_bullets", x["bullets"]))
        exp.append(card(x.get("site_title", f'{x["role"]} — {x["org"]}'),
                        f'{x["dates"]} · {x["place"]}', f'\n      <ul class="b">{lis}</ul>'))

    awards = [card(a.get("site_title", a["title"]), None,
                   f'\n      <p>{e(a.get("site_text", " ".join(a["bullets"])))}</p>')
              for a in r["awards"] if not a.get("site_custom")]

    return {"skills": skills, "education": lst(edu), "experience": lst(exp),
            "awards": "\n".join(awards)}


def resume_html(r):
    def row(left, right=""):
        return f'<div class="row"><span>{e(left)}</span><span>{e(right)}</span></div>'

    def sub(left, right=""):
        return f'<div class="sub"><span>{e(left)}</span><span>{e(right)}</span></div>'

    def ul(bs):
        return "<ul>" + "".join(f"<li>{e(b)}</li>" for b in bs) + "</ul>"

    out = [f'<h1>{e(r["name"])}</h1>', f'<p class="contact">{e(" | ".join(r["contact"]))}</p>',
           "<h2>EDUCATION</h2>"]
    for s in r["education"]:
        out.append(row(s["school"]))
        if s.get("detail"):
            out.append(sub(s["detail"], s["place"]))
        if s.get("note"):
            k, _, v = s["note"].partition(": ")
            out.append(f"<p><b>{e(k)}:</b> {e(v)}</p>" if v else f"<p>{e(k)}</p>")

    sk = r["skills"]
    out.append("<h2>TECHNICAL SKILLS</h2>")
    out.append(f'<p><b>Programming:</b> {e(", ".join(sk["Programming"]))} | '
               f'<b>Learning:</b> {e(", ".join(sk["Learning"]))}</p>')
    out += [f"<p><b>{e(k)}:</b> {e(', '.join(v))}</p>" for k, v in sk.items()
            if k not in ("Programming", "Learning")]
    out.append(f'<p><b>Certifications:</b> {e(", ".join(c["name"] for c in r["certifications"]))}</p>')

    out.append("<h2>SELECTED PROJECTS</h2>")
    for p in r["projects"]:
        out += [row(p["title"], p["dates"]), sub(p["tech"]), ul(p["bullets"])]
    out.append("<h2>TECHNICAL EXPERIENCE</h2>")
    for x in r["experience"]:
        out += [row(x["org"], x["dates"]), sub(x["role"], x["place"]), ul(x["bullets"])]
    out.append("<h2>AWARDS &amp; LEADERSHIP</h2>")
    for a in r["awards"]:
        out += [row(a["title"], a.get("dates", "")), ul(a["bullets"])]

    body = "\n".join(out)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(r["name"])} — Resume</title>
<style>
  @page {{ size:Letter; margin:.4in .55in; }}
  body {{ font-family:Calibri, "Segoe UI", Arial, sans-serif; font-size:10pt; color:#111; line-height:1.22; margin:0; }}
  h1 {{ font-size:20pt; text-align:center; margin:0; }}
  .contact {{ text-align:center; margin:.2rem 0 .5rem; }}
  h2 {{ font-size:11pt; border-bottom:1px solid #111; margin:.55rem 0 .25rem; letter-spacing:.04em; }}
  .row {{ display:flex; justify-content:space-between; font-weight:bold; margin-top:.35rem; }}
  .sub {{ display:flex; justify-content:space-between; font-style:italic; }}
  ul {{ margin:.15rem 0 0 1.1rem; padding:0; }}
  p {{ margin:.1rem 0; }}
</style>
</head>
<body>
{body}
</body>
</html>
'''


def fill(page, name, inner):
    pat = re.compile(rf"(<!-- resume:{name} -->\n).*?(\n\s*<!-- /resume:{name} -->)", re.S)
    page, n = pat.subn(lambda m: m[1] + inner + m[2], page, count=1)
    if n != 1:
        sys.exit(f"index.html is missing the <!-- resume:{name} --> markers")
    return page


def print_pdf(src, dst):
    edge = next((p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")
                 if os.path.exists(p)), None)
    if not edge:
        sys.exit("Microsoft Edge not found; cannot print resume.pdf")
    subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={dst}", "file:///" + src.replace("\\", "/")],
                   check=True, capture_output=True)
    return len(re.findall(rb"/Type\s*/Page[^s]", open(dst, "rb").read()))


def main():
    r = json.load(open(os.path.join(HERE, "resume.json"), encoding="utf-8"))
    if PHONE.search(json.dumps(r)):
        sys.exit("resume.json contains a phone number. Remove it: the site and repo are public.")

    path = os.path.join(HERE, "index.html")
    page = open(path, encoding="utf-8").read()
    for name, inner in site_regions(r).items():
        page = fill(page, name, inner)
    open(path, "w", encoding="utf-8", newline="\n").write(page)

    rh = os.path.join(HERE, "resume.html")
    open(rh, "w", encoding="utf-8", newline="\n").write(resume_html(r))
    pages = print_pdf(rh, os.path.join(HERE, "resume.pdf"))
    print(f"Built index.html, resume.html and resume.pdf ({pages} page{'s' if pages != 1 else ''}).")
    if pages > 1:
        print("Warning: the resume runs past one page.")


if __name__ == "__main__":
    main()
