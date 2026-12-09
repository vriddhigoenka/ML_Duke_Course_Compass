"""Render actual training curves and results without training or retuning. AI-generated."""
import csv
import json
import os
from pathlib import Path
from src.ingest import ROOT
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'data/evaluation/.matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    folder=ROOT/'data/reranker/experiments'
    data=json.loads((folder/'results.json').read_text())
    histories=json.loads((folder/'histories.json').read_text())
    assets=ROOT/'docs/assets'
    fig,axes=plt.subplots(2,3,figsize=(12,7),layout='constrained')
    for col,run in enumerate(histories):
        h=run['history'];selection=next(c for c in data['selection']['configurations'] if c['id']==run['config']['id'])
        epochs=[x['epoch'] for x in h]
        axes[0,col].plot(epochs,[x['train_loss'] for x in h],label='Training loss',color='#012169')
        axes[0,col].plot(epochs,[x['validation_loss'] for x in h],label='Validation loss',color='#00539B')
        axes[0,col].set_title(run['config']['id'].title()+' · '+str(selection['parameters'])+' parameters')
        axes[0,col].set_ylabel('Binary cross-entropy')
        axes[1,col].plot(epochs,[x['validation_ndcg'] for x in h],color='#012169')
        axes[1,col].axvline(selection['best_epoch'],color='#666666',linestyle='--',label='Selected epoch')
        axes[1,col].set_ylabel('Validation nDCG@5');axes[1,col].set_xlabel('Epoch');axes[1,col].set_ylim(0,1)
        for ax in axes[:,col]:ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.15)
    axes[0,0].legend(frameon=False);axes[1,0].legend(frameon=False)
    fig.suptitle('Three trained configurations · selection uses validation only',color='#012169',fontweight='bold')
    fig.savefig(assets/'reranker-training.png',dpi=170,bbox_inches='tight');plt.close(fig)
    test=[r for r in data['summary'] if r['split']=='test']
    fig,ax=plt.subplots(figsize=(7.7,4.4),layout='constrained')
    bars=ax.bar([r['method'].title() for r in test],[r['ndcg'] for r in test],color=['#666666','#00539B','#6986ad','#012169'])
    ax.bar_label(bars,fmt='%.3f',padding=5);ax.set_ylim(0,1);ax.set_ylabel('nDCG@5');ax.spines[['top','right']].set_visible(False)
    ax.set_title('Fresh held-out v2 queries · same 131-course pool',loc='left',color='#012169',pad=18)
    fig.supxlabel('10 queries / 5 intent families · incomplete AI-authored labels',fontsize=9)
    fig.savefig(assets/'reranker-comparison.png',dpi=170,bbox_inches='tight');plt.close(fig)
    with (folder/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data['summary'][0]));writer.writeheader();writer.writerows(data['summary'])
    selected=data['selection']['selected']
    auditfile=ROOT/'data/reranker/human_audit.json'
    audit=json.loads(auditfile.read_text()) if auditfile.exists() else None
    text='''# Supervised relevance scorer experiment\n\nA separate custom neural network learns to combine six relevance signals. The\npretrained MiniLM encoder is unchanged; this is not encoder fine-tuning. Original\nv1 results remain in data/evaluation/results.json. V2 scores must not be compared\nto v1 as though the query sets were identical.\n\n## Frozen data and protocol\n\nForty-eight new-worded goals form 24 intent families with two paraphrases each.\nEntire families are assigned to one split: 28 train queries (14 families, 58.3%),\n10 validation queries (5 families, 20.8%), and 10 test queries (5 families, 20.8%).\nThe splits contain 200, 74, and 76 explicitly judged goal-course pairs. These are\nAI-authored content judgments, not independent expert truth. Negative training\nexamples are explicitly selected unrelated courses, never all unjudged records.\nThere are no grade-1 examples in this small training set; targets use grades 0, 2\nand 3, divided by 3. The relevance pool remains incomplete.\n\nAll ranking comparisons use the same 131 ECE/COMPSCI candidates, exact completed\nexclusions, title-inclusive texts, and no term bonus. Neither prerequisite status\nnor requirement mapping is an input feature. The model cannot learn degree rules.\nData files and the predeclared experiment plan are hashed and frozen. The training\nmodule opens only train.json and validation.json. The test evaluator ran after\ncheckpoint selection and refuses to overwrite the saved test output. No weights\nor hyperparameters were changed after inspecting the new test results.\n\n## Custom model and actual training\n\nInputs are semantic cosine, TF-IDF cosine, goal-word coverage in the title,\ngoal-word coverage in the description, lexical rank percentile, and semantic rank\npercentile. A StandardScaler is fitted only to explicitly labeled training rows.\nThe feedforward network has two ReLU hidden layers and one output logit. A sigmoid\nyields a bounded relevance score for display/ranking, not a calibrated relevance\nprobability and never an enrollment-eligibility probability.\n\nTraining uses PyTorch, minibatches of 64 with seeded shuffling, BCEWithLogitsLoss\non graded targets, AdamW, gradient clipping, a maximum of 150 epochs, and patience\n25. Three predeclared configurations vary widths, learning rate, dropout and weight\ndecay. Epoch/configuration selection maximizes validation nDCG@5, with lower\nvalidation loss as a tie-breaker. This is a small validation search, not an\nexhaustive optimization study. The selected model is exported both as a PyTorch\ncheckpoint and NumPy weights; a numerical parity check passed.\n\n| Configuration | Hidden widths | Learning rate | Dropout | Weight decay | Best epoch | Validation nDCG@5 |\n|---|---|---:|---:|---:|---:|---:|\n'''
    for c in data['selection']['configurations']:
        text+=f"| {c['id']} | {c['hidden']} | {c['lr']} | {c['dropout']} | {c['weight_decay']} | {c['best_epoch']} | {c['validation_ndcg']:.3f} |\n"
    text+=f"\nSelected: **{selected['id']}**, 6 → "+' → '.join(map(str,selected['hidden']))+f" → 1, **{selected['parameters']} parameters**, best epoch {selected['best_epoch']}. Selection was validation-only.\n\n"
    text+='![Actual training and validation curves](assets/reranker-training.png)\n\n## Actual comparisons\n\n| Split | Method | P@5 | Recall@5 | nDCG@5 | Warm mean ms |\n|---|---|---:|---:|---:|---:|\n'
    for r in data['summary']:
        text+=f"| {r['split']} | {r['method']} | {r['precision']:.3f} | {r['recall']:.3f} | {r['ndcg']:.3f} | {r['warm_ms']:.2f} |\n"
    neural=next(r for r in test if r['method']=='neural');semantic=next(r for r in test if r['method']=='semantic')
    text+=f'''\n![Held-out comparison](assets/reranker-comparison.png)\n\nNeural minus semantic test nDCG is **{neural['ndcg']-semantic['ndcg']:+.3f}**. P@5\nand Recall@5 are the same for these methods, so the measured advantage is ordering\nwithin the incomplete label pool rather than greater coverage. No significance\ntest or student-outcome study was performed. Ten queries are only five independent\nintent families, and AI labels can favor obvious lexical/semantic signals.\n\nWarm times include query encoding and scoring after an untimed warm-up, with three\nraw repetitions per goal/method. They exclude HTTP/browser rendering, model download,\nand optional API calls. The v1 cold benchmark has not been relabeled as a v2 neural\ncold benchmark.\n\n## Human audit status\n\n'''
    text+= (f"An actual student audit reviewed {audit['summary']['graded']} training/validation pairs, with {audit['summary']['agreements']} exact grade agreements. This is a limited non-expert audit, not validation of the entire dataset or test set. Original frozen experiment results remain unchanged. See data/reranker/human_audit.json.\n" if audit else
            'A 24-pair training/validation audit form is prepared at docs/review_labels.html. No human audit result has been imported yet. Do not call these labels human validated.\n')
    text+='''\n## Limitations and failures\n\nThe new set focuses on supported topical retrieval; the original ambiguous and\nunsupported stress queries remain in v1. This model does not add an abstention\nmechanism. An irrelevant or unsupported goal can still receive plausible-looking\ncourses. Scores remain sensitive to source wording, incomplete judgments, and\ncorrelated/cross-listed descriptions. Long-text encoder truncation remains.\nOnly a tiny network was trained, on a tiny non-expert dataset; do not describe\nthis as large-scale training or production personalization.\n\nThe first evaluation attempt stopped during the neural validation pass because\nsource files were edited between module imports; the process held an older\nRetriever class without a newly added attribute. The test loop had not started.\nThe clean restart completed evaluation without any weight/configuration change.\nThis is a runtime integration fix, not an evaluation-driven model improvement.\n\n## Reproduction and artifacts\n\n- Dataset: data/reranker/{train,validation,test}.json and manifest.json.\n- Predeclared plan: data/reranker/experiment_plan.json.\n- Training: python -m src.train_reranker; refuses to overwrite a selected run.\n- Evaluation: python -m src.evaluate_reranker; refuses to overwrite test results.\n- Checkpoints, per-epoch histories, selected config and raw rankings: data/reranker/experiments/.\n- Portable inference model and checksums: models/reranker/.\n- Figures/report only: python -m src.report_reranker (does not refit or retune).\n- New model is optional in How it works; the established hybrid default is preserved.
- Fresh reproduction without overwriting artifacts: python -m src.train_reranker --run-dir tmp/reproduction-new --model-dir tmp/model-new.
- Evaluation of a separately versioned run: python -m src.evaluate_reranker --run-dir tmp/reproduction-new --model-dir tmp/model-new. This creates another test evaluation; do not use it to retune.
- A train-only reproduction check matched the selected configuration, epoch, validation metrics, and exported NumPy arrays exactly on this machine. It was a determinism check, not a new improvement iteration.\n\nFor an intentional new experiment, use a new versioned data/output directory\nand document the new protocol. Do not delete the result guards to tune against\nthe existing held-out test.\n'''
    (ROOT/'docs/training_results.md').write_text(text)
    print('Rendered training curves, comparison figure, summary.csv and exact-results report.')

if __name__=='__main__':main()
