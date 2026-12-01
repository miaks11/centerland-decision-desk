"""Case-based pooling of elicited probabilities. No historical accuracy is assumed."""
import json
from pathlib import Path
import numpy as np
from scipy.special import expit, logit
ROOT=Path(__file__).resolve().parents[1]
RUBRIC=json.loads((ROOT/'data/rubric.json').read_text())
GRADES=np.array([s['scores'] for s in RUBRIC['sources']],float)
DIMS=np.array(RUBRIC['dimension_weights'],float)
def weights(grades=GRADES, dimensions=DIMS):
    """A one-point pseudocount keeps a conflicted source available for scrutiny."""
    g=np.asarray(grades,float);d=np.asarray(dimensions,float)
    if g.shape!=(5,6) or d.shape!=(6,) or not np.isfinite(g).all() or not np.isfinite(d).all() or np.any((g<0)|(g>4)) or np.any(d<0) or d.sum()<=0:raise ValueError('Use five rows of six ratings in [0,4] and nonnegative dimension weights.')
    reliability=np.exp(np.log1p(g)@(d/d.sum()))
    return reliability/reliability.sum()
def pool(p,w,method='linear'):
    p=np.asarray(p,float);w=np.asarray(w,float)
    if method=='linear':return w@p
    if method=='log':return expit(w@logit(np.clip(p,1e-12,1-1e-12)))
    raise ValueError('Unknown pooling method')
def bayes(prior,likelihood_ratio):
    if likelihood_ratio<=0:raise ValueError('Positive likelihood ratio required')
    return expit(logit(prior)+np.log(likelihood_ratio))
def uncertainty(p):
    u=RUBRIC['uncertainty'];n=u['draws'];rng=np.random.default_rng(u['seed'])
    g=np.clip(GRADES+rng.choice([-1,0,1],(n,5,6),p=u['grade_jitter_probability']),0,4)
    d=rng.dirichlet(np.repeat(u['criterion_dirichlet_alpha'],6),n)
    raw=np.exp(np.einsum('nsd,nd->ns',np.log1p(g),d));w=raw/raw.sum(axis=1,keepdims=True)
    rating=w@p
    shared=rng.normal(0,u['shared_logodds_sd'],(n,1,1));source=rng.normal(0,u['source_logodds_sd'],(n,5,1))
    perturbed=expit(logit(p)[None,:,:]+shared+source)
    combined=np.einsum('ns,nst->nt',w,perturbed)
    return dict(credibility=np.quantile(rating,[.05,.95],axis=0),joint=np.quantile(combined,[.05,.95],axis=0),
                weight_range=np.quantile(w,[.05,.95],axis=0),full_mean=combined.mean(axis=0))
