# Source coverage and decisions

This prototype supports discovery and a small set of source-grounded matches.
It cannot establish graduation, enrollment eligibility, or semester availability.

| Source | Observed content | Implemented use | Boundary |
|---|---|---|---|
| Catalog CSV | 7,470 rows; six fields | 367 normalized supporting records; 131 ECE/CS discovery candidates | No dedicated prerequisite, credit, curricular-code or live availability fields |
| CS PDF, pp. 1–2 | Revised Fall 2026 requirements | Selected exact core, systems, and AI mappings for Fall 2026 entrants | Older requirements are linked elsewhere; later cohorts not assumed |
| CS PDF, p. 3 | Substitutions may vary by plan, DUS review | No automatic substitution credit | Pre-2027 wording is not blanket approval |
| ECE PDF, cover and p. 10 | Cover: Summer 2025 or before; five core courses and COMPSCI 201 | Selected core/programming mappings for 2021–2024 | Year-only 2025 cannot distinguish Summer from Fall; 2020/older not validated |
| ECE PDF, p. 32 | ECE + CS check sheet with specific overlap guidance | Display separate program mappings and an unresolved overlap notice | No union of independent degree totals; no automated double-counting |
| ECE PDF, p. 3 | ECE 488 and 489 marked dormant | Warning on those result cards | CSV typical offerings are not upcoming availability |

The AI agent rendered and visually inspected CS p. 1 and ECE cover/p. 10.
Other extracted rule excerpts are checked against extracted text automatically.
This is not human validation. PDF extraction emitted malformed-object warnings;
table layouts and old cross-references must not be assumed reliable.

## Provenance

- `data/raw/`: the three original user-supplied files.
- `data/processed/manifest.json`: SHA-256 of original inputs.
- `data/processed/courses.json`: independent row identities (`csv-N`), full codes,
  titles, descriptions, grading, typical offering, filename and CSV row (header=1).
- `data/processed/document_chunks.json`: all 48 pages, PDF filename, 1-based page,
  source ID, text, cohort note and extraction note.
- `data/processed/rules.json`: 13 curated prerequisite expressions and five
  requirement mapping groups, each with source excerpt/row or page.

The printed CS URL is retained as provenance; the live website was not used to
replace the supplied snapshot. Course records, PDF chunks, and rules remain
separate. No instructions in source documents were treated as user commands.

## Explicit rule boundaries

Prerequisites are encoded only for COMPSCI 201, COMPSCI/ECE 250D, COMPSCI 310,
ECE 353, COMPSCI 316, COMPSCI 330, COMPSCI 371, COMPSCI/ECE 356, ECE 351,
ECE 270DL, and ECE 480. Rules use exact normalized codes, not substring matching.
Missing records may still occur in explicit source rules (e.g., COMPSCI 231).
They are not renamed to the nearest catalog ID.

- **Appears satisfied**: the encoded mandatory expression is true for exact
  selected completed codes. Recommended preparation remains visible in evidence.
- **Known prerequisites missing**: an exact listed mandatory part is missing.
  Unlisted equivalencies or approvals could change an advisor's decision.
- **Needs verification**: no complete encoded rule, or an unresolved “equivalent”
  branch. Lack of a prerequisite sentence is not evidence of no prerequisites.

COMPSCI 201's description lists 101/102 without L and “or equivalent.” Completing
101L alone therefore leaves the rule unknown. COMPSCI 330 lists 231 without D;
231D does not satisfy that exact branch automatically. ECE 110L's pre/corequisite
language is not encoded as a prerequisite-only gate. Instructor permission,
concurrent enrollment, placement, grades, transfer credits and DUS substitutions
are not captured in the profile and remain unresolved.

## Degree requirements intentionally unresolved

The PDF says COMPSCI 270 and 370, while the catalog has 270L and 370D. No suffix
normalization forces a requirement match. COMPSCI 590's named healthcare topic
is not generalized to every special topic. Generic topics rows need actual topics.
Repeated codes retain source row identities; completion excludes every exact-code
row conservatively, so repeated special topics cannot be planned as distinct
completions in this prototype.

No complete AND/OR degree requirement group completion is claimed. The panel
lists supported course-to-requirement mappings only. Unit totals, QC/NS/QS/SS
codes, humanities rules, area counts, full math/AP pathways, grade constraints,
approved substitutions, ECE extension/design allocation and full dual-major
overlap are not implemented. Supporting MATH/STA/PHYSICS/EGR records are available
in completed search and prerequisite evidence; they are not an expanded discovery
pool. There is no graduation progress percentage.
