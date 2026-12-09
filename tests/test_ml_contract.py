"""ML safety checks for model inputs, corrupted artifacts and experiment isolation.

AI-generated. These test failure modes that could silently invalidate inference
or overwrite a selected experiment, not new model quality claims.
"""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np
import torch

from src.ingest import ROOT
from src.reranker import MODEL_DIR,NeuralReranker
from src.train_reranker import RelevanceNetwork,training_paths


class ModelContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.courses=[c for c in json.loads((ROOT/'data/processed/courses.json').read_text()) if c['candidate']]
        cls.model=NeuralReranker(cls.courses)

    def test_features_reject_wrong_shape_and_nonfinite_values(self):
        for bad in [np.zeros(6),np.zeros((2,5)),np.full((1,6),np.nan),np.full((1,6),np.inf)]:
            with self.subTest(shape=bad.shape),self.assertRaises(ValueError):self.model.score(bad)
        self.assertEqual(self.model.score(np.empty((0,6))).shape,(0,))

    def test_model_rejects_wrong_feature_order_or_encoder(self):
        for change in [dict(feature_names=list(reversed(self.model.metadata['feature_names']))),dict(encoder_revision='different-encoder')]:
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp);shutil.copy(MODEL_DIR/'weights.npz',folder)
                meta=dict(self.model.metadata,**change);(folder/'metadata.json').write_text(json.dumps(meta))
                with self.assertRaises(ValueError):NeuralReranker(self.courses,folder)

    def test_model_rejects_bad_scaler_and_layer_dimensions_even_with_valid_checksum(self):
        with np.load(MODEL_DIR/'weights.npz') as archive:original={k:archive[k] for k in archive.files}
        for change in [dict(scale=np.zeros(6)),dict(w0=np.zeros((8,5))),dict(b0=np.full(8,np.nan))]:
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp);np.savez_compressed(folder/'weights.npz',**dict(original,**change))
                meta=dict(self.model.metadata,weights_sha256=hashlib.sha256((folder/'weights.npz').read_bytes()).hexdigest())
                (folder/'metadata.json').write_text(json.dumps(meta))
                with self.assertRaises(ValueError):NeuralReranker(self.courses,folder)

    def test_new_experiment_cannot_overwrite_application_or_partial_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/'run';model=Path(tmp)/'model'
            self.assertEqual(training_paths(run,model),(run,model))
            for args in [(run,None,None),(None,model,None),(None,None,'custom-plan.json'),(run,MODEL_DIR,None)]:
                with self.subTest(args=args),self.assertRaises(ValueError):training_paths(*args)
            model.mkdir();(model/'weights.npz').write_bytes(b'partial checkpoint')
            with self.assertRaises(ValueError):training_paths(run,model)

    def test_linear_comparator_has_expected_logistic_gradient(self):
        # Synthetic mathematical check, not a Duke relevance/accuracy benchmark.
        net=RelevanceNetwork([],0.0)
        self.assertEqual(sum(p.numel() for p in net.parameters()),7)
        layer=next(m for m in net.modules() if isinstance(m,torch.nn.Linear))
        with torch.no_grad():layer.weight.zero_();layer.bias.zero_()
        x=torch.tensor([[1.,2.,0.,0.,0.,0.],[2.,1.,0.,0.,0.,0.]])
        y=torch.tensor([0.,1.])
        logits=net(x);loss=torch.nn.BCEWithLogitsLoss()(logits,y);loss.backward()
        expected=x.T@(torch.sigmoid(logits.detach())-y)/len(y)
        torch.testing.assert_close(layer.weight.grad.ravel(),expected)
        self.assertTrue(torch.isfinite(torch.nn.BCEWithLogitsLoss()(torch.tensor([-1000.,1000.]),y)))

    def test_trained_linear_export_matches_pytorch(self):
        folder=ROOT/'models/lecture_baseline'
        model=NeuralReranker(self.courses,folder)
        checkpoint=torch.load(folder/'checkpoint.pt',map_location='cpu',weights_only=True)
        net=RelevanceNetwork([],0.0);net.load_state_dict(checkpoint['state_dict']);net.eval()
        # Plausible finite signal rows; this checks export arithmetic, not ranking quality.
        x=np.array([[.5,.2,.1,.3,.8,.9],[.1,0.,0.,.1,.2,.3]],dtype=np.float32)
        with torch.no_grad():expected=net(torch.tensor((x-model.mean)/model.scale)).numpy()
        np.testing.assert_allclose(model.score(x),expected,rtol=1e-4,atol=1e-5)


if __name__=='__main__':unittest.main()
