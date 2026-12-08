import json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
o=json.load(open('analysis_sem.json')); rows=json.load(open('sem_items_unblinded.json'))
T=o['arm_table']; C={'H':'#257de0','S':'#00b894','G6':'#f47230','SG':'#6a4ce2'}
fig,ax=plt.subplots(figsize=(6.4,4.4),dpi=150)
for a in C:
    ax.scatter(T[a]['stable']*100,T[a]['claude.cls']*100,s=80,color=C[a],edgecolor='white',linewidth=2,zorder=3)
    ax.scatter(T[a]['stable']*100,T[a]['qwen.cls']*100,s=60,marker='s',facecolor='none',edgecolor=C[a],linewidth=1.6,zorder=3)
    ax.annotate(a,(T[a]['stable']*100,T[a]['claude.cls']*100),xytext=(7,4),textcoords='offset points',fontsize=9)
ax.axhline(T['REF']['claude.cls']*100,color='#999',ls='--',lw=1); ax.text(22,T['REF']['claude.cls']*100+1.5,'reference structures (reviewer B)',fontsize=8,color='#666')
ax.axhline(T['REF']['qwen.cls']*100,color='#999',ls=':',lw=1); ax.text(22,T['REF']['qwen.cls']*100+1.5,'reference structures (reviewer A)',fontsize=8,color='#666')
ax.axhline(100/21,color='#ccc',lw=.8); ax.text(22,100/21+1.5,'chance (1/21)',fontsize=8,color='#999')
ax.scatter([],[],color='#555',label='reviewer B (Claude, blind)'); ax.scatter([],[],marker='s',facecolor='none',edgecolor='#555',label='reviewer A (Qwen2.5-VL-7B)')
ax.legend(frameon=False,fontsize=8,loc='lower center'); ax.set_xlim(20,102); ax.set_ylim(0,75)
ax.set_xlabel('final structure STABLE and ended by EOS (%)'); ax.set_ylabel('blind category identification, 21-way (%)')
for s in ['top','right']: ax.spines[s].set_visible(False)
ax.set_title('Physical success vs. recognisability, 60 test prompts',fontsize=10,loc='left'); fig.tight_layout(); fig.savefig('fig_sem_tradeoff.png')
# cases
by={(r['sid'],r['arm']):r for r in rows}; sids=sorted({r['sid'] for r in rows})
al=lambda r:r['claude.alignment']
drop=sorted(sids,key=lambda s:al(by[(s,'SG')])-al(by[(s,'H')]))
good=[s for s in sids if by[(s,'SG')]['claude.cls']==by[(s,'SG')]['label'] and al(by[(s,'SG')])>=4]
cases=[('A: SG stable but loses the object',drop[0]),('B: SG stable but loses the object',drop[1]),('C: SG success, stable and recognisable',good[0] if good else drop[-1])]
fig,axs=plt.subplots(len(cases),3,figsize=(9.6,3.6*len(cases)),dpi=120)
NL=chr(10)
M={}
for k,(t,s) in enumerate(cases):
    for j,a in enumerate(['REF','H','SG']):
        r=by[(s,a)]; ax=axs[k][j]; ax.imshow(Image.open(f"blind/img/{r['id']}.jpg")); ax.axis('off')
        st='reference' if r['stable'] is None else ('stable' if r['stable'] else 'unstable')
        hd=(t+NL+'"'+r['caption'][:64]+'"'+NL) if j==1 else NL+NL
        ax.set_title(hd+f"{a}: {r['n']} bricks, {st}; reviewer B: {r['claude.cls']}, align {r['claude.alignment']}",fontsize=8)
    M[t]=s
fig.tight_layout(); fig.savefig('fig_sem_cases.png'); json.dump(M,open('cases.json','w'),indent=1); print(M)
