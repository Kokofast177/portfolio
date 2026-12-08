# Portfolio

Live at https://konstantin-roussev.vercel.app. Every push to `main` redeploys on Vercel.

## Updating from the resume

The Skills, Education, Experience and Awards sections, and `resume.pdf`, are generated from `resume.json`.

1. Edit `resume.json`.
2. Run `python build.py`. It needs Python 3.9+ and Microsoft Edge.
3. Check the page, then commit and push.

`build.py` only rewrites the parts of `index.html` between `<!-- resume:NAME -->` markers. The hero, About, project cards and the SkillsUSA medals are hand-written, so edit them directly in `index.html`.

The build stops if `resume.json` contains a phone number, because this site and repo are public.

Optional `site_title`, `site_bullets` and `site_text` fields give an entry shorter wording on the site than on the PDF. `"site_custom": true` keeps an award off the generated list (used for the hand-made SkillsUSA card). New skills get a logo by adding an entry to `icons`; prefix the URL with `mono:` for a black logo that should turn white in dark mode.
