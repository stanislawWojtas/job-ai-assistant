# Frontend style guide: Blueprint, Navy + orange (P5)

Approved by Stanisław on 2026-11-25. Reference mock-up: https://claude.ai/artifact/HVfF9B5UPzAUNsV11NMiYL (section P5),
local copy: `blueprint-palettes-mock.html` (same folder).
All screens mock-up: https://claude.ai/artifact/RaPjauFBdfNfcuhTXDpGhm (local copy `screens-mock.html`, same folder).

## Decisions
- UI language: English.
- Cover letter lives on the analysis result screen (no separate page).
- Three separate PRs: (1) skeleton + login/register (no CORS: the Vite proxy keeps the API on the same origin), (2) CVs, job offers, skill profile, (3) analysis + cover letter.
- Grid background (engineering paper) ONLY on the analysis result screen (`/analyses/:id`). Other screens: plain cool white.
- Detected skills on CV and job offer detail screens: chips; clicking a chip expands its evidence (section + line). No three-column sections there.

## Colours (Tailwind v4 `@theme` in `frontend/src/index.css`)
| Token | Hex | Use |
|---|---|---|
| `navy` | `#0f1d4a` | text, rules, nav bar background, warning bar background |
| `navy-muted` | `#4a5680` | secondary text, hints section |
| `orange` | `#ea580c` | main score, missing skills heading, primary button, active rule accents |
| `orange-light` | `#ffb27a` | active nav item (on navy) |
| `grid` | `#e8ebf5` | 1px grid lines, 24px cells (analysis screen only) |
| `dash` | `#aab3d6` | dashed separators between skill rows, input borders |
| `paper` | `#ffffff` | page and card background |

Matched section heading = navy, Hints = navy-muted, Missing = orange.

## Typography
- Text and headings: Space Grotesk (400, 500, 700).
- Requirement weights (`required`, `nice to have`) and other small technical labels: IBM Plex Mono 500, 12px, orange.
- Sizes: main score 64–104px bold (tracking -0.04em), page title 30px bold, section heading 18px bold, body 14–15px, helper text 13px.

## Components
- Nav bar: navy background, white links, active link in orange-light with a 2px underline; 4px orange top border.
- Sections: 3px top border in the section colour, white background, no shadows, no rounded corners.
- Skill row: name bold, weight in mono on the right, evidence 13px muted below; rows separated by 1px dashed `dash`.
- Chip (CV/offer screens): square corners, 1px navy border, Space Grotesk 13px; expanded chip shows the evidence below.
- Warning (unsupported skills): full-width navy bar with white bold text.
- Buttons: square; primary = orange background, white text; secondary = white background, orange 1px border and text.
- Textarea: 1px dashed-colour border, white background.
- No shadows, no border radius, no dark mode.

## CV and job offer screens (decided 2026-11-25)
- Master–detail: left column (300px, sticky) with a search box and the list; right column shows the selected item. Routes `/cvs/:id` and `/jobs/:id`; `/cvs` and `/jobs` select the newest item.
- Search filters on the client (name for CVs, title + company for offers). No pagination: hundreds of items load fine from one GET.
- Offers list: sort "Newest first" / "Best match first"; badge with the best `score_final` of that offer from `GET /analyses` (joined on the client), "not analyzed" otherwise.
- The selected CV/offer is rendered as a paper sheet from its text: all-caps short lines (CV) or known headings (offer) become section headings. Clicking a skill chip highlights the evidence line in the sheet.
- The original PDF is not stored by the backend (only extracted text), so showing the PDF itself is future work.

## Home screen (decided 2026-11-25)
- Route `/`, start screen after login; the logo and a "Home" nav item lead to it.
- Counts line (CVs, offers, analyses, profile skills), the quick analysis bar (CV + offer + Analyze), 3 most recent analyses as cards with the big final score, 3 most recent CVs as paper thumbnails (the CV sheet scaled down with CSS), 5 most recent offers with match badges. Each block links to its full list.
- Only existing GET endpoints (`/cvs`, `/jobs`, `/analyses`, `/me/skills`); thumbnails need the CV text, so the 3 recent CVs are fetched with `GET /cvs/{id}`. No statistics or charts.

## Starting an analysis (decided 2026-11-25)
- Main path: on the job offer view, a CV picker (native select, newest CV preselected) joined with an Analyze button runs the analysis in one click. CVs are few, so a select is enough there.
- Home and Analyses: CV and offer are picked with a searchable field (combobox): click, type a few letters, the list below shows up to 6 matches (title, company, date). Plain input + list, no library.
- CV view: "Analyze with an offer" goes to Analyses with that CV preselected.
