"""Regression checks for actual trained weights, isolation and neural retrieval. AI-generated."""
import hashlib
import json
import unittest
import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from src.ingest import ROOT
from src.retrieval import Retriever
from src.reranker import NeuralReranker,MODEL_DIR,signals
from src.train_reranker import RelevanceNetwork

class RerankerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=Retriever();cls.folder=ROOT/'data/reranker'
        cls.manifest=json.loads((cls.folder/'manifest.json').read_text())

    def test_frozen_split_hashes_and_family_isolation(self):
        families=[]
        for name,count in [('train',28),('validation',10),('test',10)]:
            p=self.folder/f'{name}.json'
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),self.manifest['hashes'][p.name])
            queries=json.loads(p.read_text())['queries'];self.assertEqual(len(queries),count)
            families.append({q['family'] for q in queries})
        for i in range(3):
            for j in range(i):self.assertFalse(families[i]&families[j])

    def test_judgments_are_real_records_and_explicit(self):
        records={c['id']:c for c in self.r.pool}
        for split in ['train','validation','test']:
            for q in json.loads((self.folder/f'{split}.json').read_text())['queries']:
                for label in q['judgments']:
                    self.assertEqual(records[label['course_id']]['code'],label['code'])
                    self.assertEqual(records[label['course_id']]['description'],label['source']['excerpt'])

    def test_scaler_fits_only_judged_training_pairs(self):
        rows=[]
        for q in json.loads((self.folder/'train.json').read_text())['queries']:
            allowed,x,_,_=signals(self.r,q['query'],q['completed'])
            ids={self.r.pool[i]['id']:j for j,i in enumerate(allowed)}
            rows.extend(x[ids[label['course_id']]] for label in q['judgments'])
        expected=StandardScaler().fit(np.stack(rows))
        model=self.r.reranker
        np.testing.assert_allclose(model.mean,expected.mean_,rtol=1e-5,atol=1e-6)
        np.testing.assert_allclose(model.scale,expected.scale_,rtol=1e-5,atol=1e-6)

    def test_actual_numpy_export_matches_pytorch(self):
        checkpoint=torch.load(MODEL_DIR/'checkpoint.pt',map_location='cpu',weights_only=True)
        cfg=checkpoint['config'];net=RelevanceNetwork(cfg['hidden'],cfg['dropout'])
        net.load_state_dict(checkpoint['state_dict']);net.eval()
        _,x,_,_=signals(self.r,'investigate packets and routing protocols')
        model=self.r.reranker
        normalized=torch.tensor((x-model.mean)/model.scale)
        with torch.no_grad():expected=net(normalized).numpy()
        np.testing.assert_allclose(model.score(x),expected,rtol=1e-4,atol=1e-5)

    def test_selected_configuration_uses_validation(self):
        result=json.loads((self.folder/'experiments/selection.json').read_text())
        self.assertFalse(result['test_accessed'])
        best=max(result['configurations'],key=lambda x:(x['validation_ndcg'],-x['validation_loss']))
        self.assertEqual(best['id'],result['selected']['id'])
        self.assertEqual(result['selected']['parameters'],97)

    def test_neural_excludes_completed_and_returns_real_records(self):
        self.assertIsNotNone(self.r.reranker)
        completed=['COMPSCI 371','COMPSCI 201']
        rows=self.r.rank('learn machine learning from labeled data',completed,method='neural')
        self.assertEqual(len(rows),5)
        self.assertTrue(all(x['course']['code'] not in completed for x in rows))
        self.assertEqual(self.r.rank('',method='neural'),[])
        self.assertEqual(self.r.rank('AI',[c['code'] for c in self.r.pool],method='neural'),[])

    def test_review_packet_never_exposes_test_labels(self):
        packet=json.loads((self.folder/'review_packet.json').read_text())
        self.assertEqual(len(packet['items']),24)
        self.assertTrue(all(x['split'] in ['train','validation'] for x in packet['items']))

if __name__=='__main__':unittest.main()
