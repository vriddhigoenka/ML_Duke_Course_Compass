"""Reproducible source ingestion. AI-generated implementation; see ATTRIBUTION.md."""
import csv
import hashlib
import json
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw'
OUT = ROOT / 'data/processed'

def ingest():
    OUT.mkdir(parents=True, exist_ok=True)
    courses = []
    path = RAW / 'courses-report.2026-12-04.csv'
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        expected = ['Subject code', 'Catalog Number', 'Course Title', 'Course Description',
                    'Grading Basis', 'Course Typically Offered']
        if reader.fieldnames != expected:
            raise ValueError(f'Unexpected CSV schema: {reader.fieldnames}')
        for rownum, r in enumerate(reader, 2):
            subject, number = r['Subject code'].strip(), r['Catalog Number'].strip()
            if subject not in {'COMPSCI', 'ECE', 'MATH', 'STA', 'PHYSICS', 'EGR'}:
                continue
            code = f'{subject} {number}'
            courses.append(dict(id=f'csv-{rownum}', code=code, subject=subject, number=number,
                title=r['Course Title'], description=r['Course Description'],
                grading=r['Grading Basis'], typical=r['Course Typically Offered'],
                candidate=subject in {'COMPSCI', 'ECE'} and not number.endswith('L9')
                    and r['Grading Basis'] != 'Transfer Grading Basis',
                source=dict(id=f'csv-{rownum}', filename=path.name, row=rownum,
                            excerpt=r['Course Description'], cohort='Not specified in CSV')))
    chunks = []
    for path in sorted(RAW.glob('*.pdf')):
        for page, p in enumerate(PdfReader(path).pages, 1):
            text = p.extract_text() or ''
            chunks.append(dict(id=f'{"cs" if path.name.startswith("Bachelor") else "ece"}-p{page}',
                filename=path.name, page=page, text=text,
                cohort='Fall 2026 CS entrants; pre-2026 rules referenced elsewhere' if path.name.startswith('Bachelor')
                else 'Cover: Summer 2025 or before; some check sheets conflict. Year-only 2025 is ambiguous.',
                url='https://cs.duke.edu/undergraduate/degrees/BS' if path.name.startswith('Bachelor') else None,
                extraction_note='Text extraction may damage tables; selected rule pages visually checked by AI agent.'))
    for name, value in [('courses.json', courses), ('document_chunks.json', chunks)]:
        (OUT / name).write_text(json.dumps(value, indent=2))
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(RAW.iterdir()) if p.is_file()}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(f'{len(courses)} supporting records; {sum(c["candidate"] for c in courses)} discovery candidates; {len(chunks)} PDF pages')

if __name__ == '__main__':
    ingest()
