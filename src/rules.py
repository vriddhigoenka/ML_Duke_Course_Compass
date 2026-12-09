"""Conservative exact-ID rules. AI-authored, source excerpts retained in rules.json."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def evaluate_tree(tree, completed):
    """Three-valued AND/OR: False means an exact listed course is missing."""
    if isinstance(tree, str):
        return tree in completed
    if 'unknown' in tree:
        return None
    op = 'all' if 'all' in tree else 'any'
    values = [evaluate_tree(t, completed) for t in tree[op]]
    if op == 'all':
        return False if False in values else (None if None in values else True)
    return True if True in values else (None if None in values else False)

def tree_text(t):
    if isinstance(t, str):
        return t
    if 'unknown' in t:
        return t['unknown']
    op = 'all' if 'all' in t else 'any'
    return '(' + (' AND ' if op == 'all' else ' OR ').join(tree_text(x) for x in t[op]) + ')'

def prerequisite(course, completed, rules):
    rule = rules['prerequisites'].get(course['code'])
    if not rule:
        condition=re.search(r'[^.]*?(?:pre.?requisit|pre/corequisit|permission|consent)[^.]*\.?',course['description'],re.I)
        detail=('Catalog condition is not encoded as a complete rule: '+condition.group(0).strip()[:450]
                if condition else 'No explicit prerequisite condition was identified in this supplied description. Missing information is not proof of eligibility.')
        return dict(status='Needs verification', detail=detail, source=course['source'])
    value = evaluate_tree(rule['tree'], set(completed))
    status = 'Appears satisfied' if value is True else ('Known prerequisites missing' if value is False else 'Needs verification')
    return dict(status=status, detail=tree_text(rule['tree']) + '. ' + rule.get('note', '') + ' Exact catalog IDs only; unlisted equivalencies need review.', source=rule['source'])

def applicable(r, major, year):
    return r['program'] in major and r['min_year'] <= year <= r['max_year']

def matches(code, major, year, rules):
    return [r for r in rules['requirements'] if code in r['courses'] and applicable(r, major, year)]

def coverage(major, year):
    notes = []
    if 'CS' in major:
        notes.append('CS: selected Fall 2026 requirement mappings active.' if year == 2026 else
                     'CS: definitive mappings disabled. Supplied revised rules explicitly cover Fall 2026 entrants; older rules are elsewhere and future applicability is unverified.')
    if 'ECE' in major:
        notes.append('ECE: selected core mappings active for 2021–2024 entrants.' if 2021 <= year <= 2024 else
                     'ECE: mappings disabled. Cover says Summer 2025 or before, check sheets differ, and the profile records only a year. Confirm the appropriate handbook with an advisor.')
    if major == 'ECE + CS':
        notes.append('Program matches are shown separately. Overlap, substitutions, and double-counting are unresolved; independent BS and BSE totals are not combined.')
    return notes

def load_rules():
    return json.loads((ROOT / 'data/processed/rules.json').read_text())
