"""Train three custom neural networks, select on validation only, save all curves.

AI-generated. This module intentionally never opens test.json. No human-label claims.
"""
import copy
import hashlib
import json
import random
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from sklearn.preprocessing import StandardScaler
from src.ingest import ROOT
from src.retrieval import Retriever,MODEL_ID,MODEL_REVISION
from src.reranker import FEATURE_NAMES,MODEL_DIR,signals,fingerprint,feature_matrix
from src.evaluate import metrics

DATA=ROOT/'data/reranker'
OUT=ROOT/'data/reranker/experiments'

class RelevanceNetwork(nn.Module):
    """ReLU MLP; hidden=[] gives a seven-parameter linear-logit comparator."""
    def __init__(self,hidden,dropout):
        super().__init__()
        layers=[];size=6
        for width in hidden:
            layers.extend([nn.Linear(size,width),nn.ReLU(),nn.Dropout(dropout)]);size=width
        layers.append(nn.Linear(size,1))
        self.network=nn.Sequential(*layers)

    def forward(self,x):return self.network(x).squeeze(-1)

def load_split(name,manifest):
    file=DATA/f'{name}.json'
    if hashlib.sha256(file.read_bytes()).hexdigest()!=manifest['hashes'][file.name]:
        raise ValueError('Frozen dataset modified: '+file.name)
    return json.loads(file.read_text())['queries']

def prepare(queries,retriever):
    result=[]
    for q in queries:
        allowed,x,_,_=signals(retriever,q['query'],q['completed']);x=feature_matrix(x)
        ids=[retriever.pool[i]['id'] for i in allowed]
        mapping={id:i for i,id in enumerate(ids)}
        labels=q['judgments']
        if not labels or len({j['course_id'] for j in labels})!=len(labels):
            raise ValueError('Each training/validation query needs unique explicit judgments.')
        if any(j['course_id'] not in mapping or j['grade'] not in [0,1,2,3] for j in labels):
            raise ValueError('Judgments must reference eligible candidates with grades from zero to three.')
        labelled=[(mapping[j['course_id']],j['grade']/3) for j in labels]
        result.append(dict(query=q,ids=ids,x=x,labelled=labelled))
    return result

def training_paths(out_dir=None,model_dir=None,plan_file=None):
    """A new experiment must never replace the app's selected model by accident."""
    if bool(out_dir)!=bool(model_dir):
        raise ValueError('Provide both --run-dir and --model-dir for a separate experiment.')
    if plan_file and not out_dir:
        raise ValueError('A custom plan requires separate --run-dir and --model-dir outputs.')
    run_out=Path(out_dir) if out_dir else OUT
    model_out=Path(model_dir) if model_dir else MODEL_DIR
    if out_dir and (run_out.resolve()==OUT.resolve() or model_out.resolve()==MODEL_DIR.resolve()):
        raise ValueError('Separate experiments cannot target the original run or application model.')
    # Existing checkpoints can survive an interrupted run: never silently replace them.
    for path in [run_out,model_out]:
        if path.exists() and any(path.iterdir()):
            raise ValueError(f'Output directory is not empty: {path}. Choose a fresh experiment directory.')
    return run_out,model_out

def run(out_dir=None,model_dir=None,plan_file=None):
    run_out,model_out=training_paths(out_dir,model_dir,plan_file)
    run_out.mkdir(parents=True,exist_ok=True)
    if (run_out/'selection.json').exists():raise SystemExit('A selected run already exists. Preserve it; use a separately versioned experiment for changes.')
    manifest=json.loads((DATA/'manifest.json').read_text())
    plan_path=Path(plan_file) if plan_file else DATA/'experiment_plan.json'
    plan=json.loads(plan_path.read_text())
    train=load_split('train',manifest);validation=load_split('validation',manifest)
    assert not ({q['family'] for q in train}&{q['family'] for q in validation})
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    r=Retriever()
    if r.model is None:raise RuntimeError(r.semantic_error)
    training=prepare(train,r);valid=prepare(validation,r)
    # Only explicitly judged training examples contribute scaler statistics or gradients.
    x=np.stack([row['x'][i] for row in training for i,y in row['labelled']])
    y=np.array([y for row in training for i,y in row['labelled']],dtype=np.float32)
    # Lecture 05: scale features, then reuse these TRAIN statistics everywhere.
    scaler=StandardScaler().fit(x)
    tx=torch.tensor(scaler.transform(x),dtype=torch.float32);ty=torch.tensor(y)
    vx=torch.tensor(np.concatenate([scaler.transform(row['x'][[i for i,y in row['labelled']]]) for row in valid]),dtype=torch.float32)
    vy=torch.tensor([y for row in valid for i,y in row['labelled']],dtype=torch.float32)
    validation_tensors=[torch.tensor(scaler.transform(row['x']),dtype=torch.float32) for row in valid]
    # Lectures 03/04: sigmoid + cross entropy, fused for numerical stability.
    # Targets are graded relevance / 3, not hard classes or measured probabilities.
    # Keep logits here: applying sigmoid before this loss would apply it twice.
    criterion=nn.BCEWithLogitsLoss()
    summaries=[];all_histories=[];best_global=None
    for config in plan['configs']:
        seed=plan['seed'];random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
        net=RelevanceNetwork(config['hidden'],config['dropout'])
        optimizer=torch.optim.AdamW(net.parameters(),lr=config['lr'],weight_decay=config['weight_decay'])
        loader=DataLoader(TensorDataset(tx,ty),batch_size=plan['batch_size'],shuffle=True,
                          generator=torch.Generator().manual_seed(seed))
        history=[];best_key=(-1.,-float('inf'));best_state=None;best_epoch=None;wait=0
        for epoch in range(1,plan['max_epochs']+1):
            net.train();losses=[]
            for bx,by in loader:
                optimizer.zero_grad(set_to_none=True);loss=criterion(net(bx),by)
                if not torch.isfinite(loss):raise ValueError('Non-finite training loss; aborting without model export.')
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(),1.0,error_if_nonfinite=True);optimizer.step();losses.append((float(loss.detach()),len(by)))
            net.eval()  # Lecture 05: disable dropout for validation/inference.
            with torch.no_grad():
                val_loss=float(criterion(net(vx),vy))
                values=[]
                for row,features in zip(valid,validation_tensors):
                    score=net(features).numpy()
                    order=sorted(range(len(score)),key=lambda i:(-float(score[i]),row['ids'][i]))[:5]
                    values.append(metrics([row['ids'][i] for i in order],row['query']['judgments'])['ndcg'])
                ndcg=float(np.mean(values))
            if not np.isfinite([val_loss,ndcg]).all():raise ValueError('Non-finite validation result; aborting without model export.')
            history.append(dict(epoch=epoch,train_loss=sum(a*b for a,b in losses)/len(y),validation_loss=val_loss,validation_ndcg=ndcg))
            key=(ndcg,-val_loss)
            if key>best_key:
                best_key=key;best_state=copy.deepcopy(net.state_dict());best_epoch=epoch;wait=0
            else:wait+=1
            if wait>=plan['patience']:break
        # Lecture 05: use the best validation checkpoint, not the final epoch.
        net.load_state_dict(best_state);net.eval()
        summary=dict(**config,best_epoch=best_epoch,epochs_run=len(history),validation_ndcg=best_key[0],validation_loss=-best_key[1],
                     parameters=sum(p.numel() for p in net.parameters()))
        summaries.append(summary);all_histories.append(dict(config=config,history=history))
        torch.save(dict(state_dict=best_state,config=config,scaler_mean=scaler.mean_.tolist(),scaler_scale=scaler.scale_.tolist()),run_out/f'{config["id"]}.pt')
        print(json.dumps(summary),flush=True)
        if best_global is None or best_key>best_global[0]:best_global=(best_key,summary,net)
    _,selected,net=best_global
    model_out.mkdir(exist_ok=True,parents=True)
    arrays=dict(mean=scaler.mean_.astype(np.float32),scale=scaler.scale_.astype(np.float32))
    for i,layer in enumerate(m for m in net.network if isinstance(m,nn.Linear)):
        arrays[f'w{i}']=layer.weight.detach().numpy();arrays[f'b{i}']=layer.bias.detach().numpy()
    np.savez_compressed(model_out/'weights.npz',**arrays)
    torch.save(dict(state_dict=net.state_dict(),config=selected),model_out/'checkpoint.pt')
    metadata=dict(**selected,feature_names=FEATURE_NAMES,corpus_sha256=fingerprint(r.pool),
        weights_sha256=hashlib.sha256((model_out/'weights.npz').read_bytes()).hexdigest(),
        dataset_hashes=manifest['hashes'],encoder=MODEL_ID,encoder_revision=MODEL_REVISION,seed=plan['seed'],
        trained_at=datetime.now(timezone.utc).isoformat(),label_provenance='Frozen AI-authored targets; any audit corrections are separate and not applied; not expert truth',
        selection='Validation-only; test file not opened by training module',prediction='Bounded relevance score, not calibrated probability or eligibility')
    (model_out/'metadata.json').write_text(json.dumps(metadata,indent=2))
    # Export parity is checked on known training features before publishing the checkpoint.
    from src.reranker import NeuralReranker
    exported=NeuralReranker(r.pool,path=model_out)
    with torch.no_grad():expected=net(tx[:32]).numpy()
    np.testing.assert_allclose(exported.score(x[:32]),expected,rtol=1e-4,atol=1e-5)
    (run_out/'histories.json').write_text(json.dumps(all_histories,indent=2))
    (run_out/'selection.json').write_text(json.dumps(dict(selected=selected,configurations=summaries,
        split_counts=manifest['counts'],scaler_fit='200 explicitly judged training pairs only',
        export_parity='passed: PyTorch vs NumPy on 32 training rows',test_accessed=False,
        plan_sha256=hashlib.sha256(plan_path.read_bytes()).hexdigest()),indent=2))
    print('Selected:',selected['id'],'; test set remains unopened.',flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--run-dir');parser.add_argument('--model-dir');parser.add_argument('--plan-file')
    args=parser.parse_args();run(args.run_dir,args.model_dir,args.plan_file)
