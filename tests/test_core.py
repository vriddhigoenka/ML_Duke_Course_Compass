"""Meaningful source/rule/retrieval regression checks. AI-generated fixtures."""
import json
import unittest
from unittest.mock import patch
from src.ingest import ROOT
from src.rules import evaluate_tree, prerequisite, matches, load_rules, coverage
from src.retrieval import Retriever
from src.server import recommend, inspect_courses
from src.evaluate import metrics
from src.explanations import explain

class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=Retriever(semantic=False)
        cls.rules=load_rules()
        cls.bycode={c['code']:c for c in cls.r.courses}

    def test_synthetic_three_valued_and_or(self):
        # Clearly synthetic logic fixtures, not invented Duke prerequisites.
        tree={'all':['X 1',{'any':['Y 2','Y 3']}]}
        self.assertTrue(evaluate_tree(tree,{'X 1','Y 3'}))
        self.assertFalse(evaluate_tree(tree,{'X 1'}))
        self.assertFalse(evaluate_tree(tree,{'Y 2'}))
        self.assertIsNone(evaluate_tree({'any':['X 1',{'unknown':'permission'}]},set()))
        self.assertTrue(evaluate_tree({'any':['X 1',{'unknown':'permission'}]},{'X 1'}))
        self.assertFalse(evaluate_tree({'all':['X 1',{'unknown':'permission'}]},set()))
        self.assertIsNone(evaluate_tree({'all':['X 1',{'unknown':'permission'}]},{'X 1'}))

    def test_real_prerequisite_and_or(self):
        c=self.bycode['COMPSCI 310']
        self.assertEqual(prerequisite(c,['COMPSCI 201','ECE 250D'],self.rules)['status'],'Appears satisfied')
        self.assertEqual(prerequisite(c,['COMPSCI 201'],self.rules)['status'],'Known prerequisites missing')

    def test_suffix_not_erased(self):
        c=self.bycode['COMPSCI 330']
        self.assertEqual(prerequisite(c,['COMPSCI 201','COMPSCI 231D'],self.rules)['status'],'Known prerequisites missing')
        self.assertIn('COMPSCI 270L',self.bycode)
        self.assertFalse(matches('COMPSCI 270L','CS',2026,self.rules))

    def test_equivalent_unknown(self):
        c=self.bycode['COMPSCI 201']
        self.assertEqual(prerequisite(c,['COMPSCI 101L'],self.rules)['status'],'Needs verification')

    def test_absent_prerequisite_is_unknown(self):
        self.assertEqual(prerequisite(self.bycode['ECE 230L'],[],self.rules)['status'],'Needs verification')

    def test_cohort_gates(self):
        self.assertTrue(matches('COMPSCI 371','CS',2026,self.rules))
        for year in [2024,2025,2027]: self.assertFalse(matches('COMPSCI 371','CS',year,self.rules))
        self.assertTrue(matches('ECE 110L','ECE',2024,self.rules))
        for year in [2020,2025,2026]: self.assertFalse(matches('ECE 110L','ECE',year,self.rules))
        self.assertIn('double-counting',' '.join(coverage('ECE + CS',2024)))

    def test_requirement_excerpts(self):
        chunks={c['id']:c for c in json.loads((ROOT/'data/processed/document_chunks.json').read_text())}
        for r in self.rules['requirements']:
            self.assertIn(r['source']['excerpt'],chunks[r['source']['id']]['text'])

    def test_catalog_identity_and_pool(self):
        self.assertEqual(len({c['id'] for c in self.r.courses}),len(self.r.courses))
        self.assertIn('ECE 449',[c['code'] for c in self.r.pool])
        self.assertNotIn('ECE 110L9',[c['code'] for c in self.r.pool])
        self.assertEqual({c['subject'] for c in self.r.pool},{'ECE','COMPSCI'})
        self.assertTrue(all(c['source']['row']>=2 for c in self.r.pool))

    def test_recommendation_end_to_end(self):
        p=dict(goal='operating systems processes memory',major='CS',year=2026,
               completed=['COMPSCI 310','COMPSCI 201','COMPSCI 250D'],method='lexical')
        d=recommend(p,self.r,self.rules)
        self.assertEqual(len(d['results']),5)
        for item in d['results']:
            c=item['course'];self.assertNotIn(c['code'],p['completed'])
            self.assertIn(item['explanation']['quote'],c['description'])
            self.assertIn(c['id'],{x['id'] for x in self.r.courses})
        self.assertTrue(d['supported'])

    def test_compare_with_current_profile(self):
        c=self.bycode['COMPSCI 310']
        rows=inspect_courses(dict(ids=[c['id']],major='CS',year=2026,completed=['COMPSCI 201','COMPSCI 250D']),self.r,self.rules)
        self.assertEqual(rows[0]['prerequisite']['status'],'Appears satisfied')

    def test_explicit_semantic_unavailable(self):
        with self.assertRaises(ValueError):self.r.rank('AI',method='semantic')
        self.assertEqual(self.r.rank('',method='lexical'),[])
        self.assertEqual(self.r.rank('memory',[c['code'] for c in self.r.pool],method='lexical'),[])

    def test_metrics_known_fixture(self):
        m=metrics(['a','b','z'],[{'course_id':'a','grade':3},{'course_id':'b','grade':2}])
        self.assertEqual(m['precision'],.4);self.assertEqual(m['recall'],1);self.assertEqual(m['ndcg'],1)

    def test_api_error_and_id_rejection(self):
        c=self.bycode['COMPSCI 371']
        with patch.dict('os.environ',{'OPENAI_API_KEY':'test-only'}):
            with patch('urllib.request.urlopen',side_effect=TimeoutError):
                result=explain(c,'learn machine learning',True)
                self.assertTrue(result['api_status'].startswith('fallback'))
                self.assertIn(result['quote'],c['description'])
            from io import BytesIO
            wrong={'choices':[{'message':{'content':json.dumps({'course_id':'invented','source_id':c['id'],'quote':'invented'})}}]}
            with patch('urllib.request.urlopen',return_value=BytesIO(json.dumps(wrong).encode())):
                result=explain(c,'learn machine learning',True)
                self.assertTrue(result['api_status'].startswith('fallback'))

if __name__=='__main__':unittest.main()
