"""Report a validation-only linear comparator without opening any held-out labels.

AI-generated. Reads saved training selections, never reselects the app model.
"""
import json
from src.ingest import ROOT


def main():
    folder=ROOT/'data/reranker'
    linear=json.loads((folder/'lecture_baseline/selection.json').read_text())
    original=json.loads((folder/'experiments/selection.json').read_text())
    assert not linear['test_accessed'] and not original['test_accessed']
    rows=[]
    for label,selection in [('Linear relevance scorer',linear),('Original selected MLP',original)]:
        selected=selection['selected']
        rows.append(dict(model=label,parameters=selected['parameters'],best_epoch=selected['best_epoch'],
            validation_ndcg=selected['validation_ndcg'],validation_bce=selected['validation_loss']))
    result=dict(scope='Validation-only development diagnostic added after the original test report; no new test evaluation, selection or app promotion.',
        comparison=rows,split_counts=linear['split_counts'],
        caution='Same features, labels, optimizer settings, batch size and stopping rule as small MLP, but model-specific seeded initialization and selected epoch. This does not establish a causal benefit or statistically significant generalization improvement.',
        app_model='Original 97-parameter MLP remains the selectable neural method; default retrieval is hybrid.')
    (folder/'lecture_baseline/comparison.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
