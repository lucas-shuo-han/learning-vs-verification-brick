"""Prediction: per-prompt semantic harm of the support rule grows with the number of rule-violating steps in the
gold (reference, dataset-order) trajectory and in the unconstrained model trajectory H."""
import json,re,collections,numpy as np
from scipy.stats import spearmanr, mannwhitneyu
import cf_local_veto as cf
rows=json.load(open('../mech1/sem/sem_items_unblinded.json'))
by={(r['sid'],r['arm']):r for r in rows}
R={r['structure_id']:r for r in cf.R}
def ninv(bs): inv,g,_=cf.analyse(bs); return sum(inv), sum(1 for k in range(len(bs)) if inv[k] and k in g)
out={}
X=[];Yal=[];Ycl=[];XH=[]; Xrescued=[]
for s,r in R.items():
    ref=cf.parse(cf.REF[s]); a,b=ninv(ref); X.append(a/len(ref))
    h=cf.parse(r['arms']['H']['bricks']); ha,hb=ninv(h); XH.append(hb)  # rescued (completable) violations in H
    Yal.append(by[(s,'S')]['claude.alignment']-by[(s,'H')]['claude.alignment'])
    c=lambda arm:(by[(s,arm)]['claude.cls']==r['label'])
    Ycl.append(int(c('S'))-int(c('H')))
for nm,x in [('ref_invalid_share',X),('H_rescued_invalid_count',XH)]:
    out[nm]={'spearman_vs_dAlign_S_minus_H':[round(v,3) for v in spearmanr(x,Yal)],'spearman_vs_dID':[round(v,3) for v in spearmanr(x,Ycl)]}
    med=np.median(x); hi=[y for xx,y in zip(x,Yal) if xx>med]; lo=[y for xx,y in zip(x,Yal) if xx<=med]
    out[nm]['dAlign_high_vs_low']=[round(np.mean(hi),3),round(np.mean(lo),3),round(mannwhitneyu(hi,lo).pvalue,4),len(hi),len(lo)]
print(json.dumps(out,indent=1))
