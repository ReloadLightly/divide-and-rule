"""Post-seal audit of all M3b estimates from the individual outcome file."""
from pathlib import Path
import csv, gzip, itertools, math, resource
from collections import Counter
import numpy as np

if not __debug__:
    raise RuntimeError("audit requires enabled assertions")

root=Path("results/m3b")
arms='C E L KC KE KL HC HE HL live'.split()
states='RR RA AR AA tie'.split()
groups=['all',*states]
orient=['6','9','pooled']
with gzip.open(root/'outcomes.csv.gz','rt') as stream:
    reader=csv.DictReader(stream)
    fields=reader.fieldnames[6:]
    acc=np.zeros((2,5,10,len(fields),800))
    counts=np.zeros((2,5,10,800),int)
    changes=Counter()
    n=0
    for (block,pair,k),g in itertools.groupby(reader,lambda r:(int(r['block']),int(r['pair']),r['orientation'])):
        rows=list(g)
        assert [r['arm'] for r in rows]==arms and len(set(r['initial'] for r in rows))==1
        assert (block,pair,k)==(n//16,(n%16)//2,str(6+3*(n%2)))
        n+=1
        if rows[0]['initial']=='AA':
            changes[''.join(r['terminal'] for r in rows[:3])]+=1
        for r in rows:
            vals={s:float(r[s]) for s in fields}
            assert sum(vals[s] for s in states)==1 and vals[r['terminal']]==1
            x,y=vals['margin_A'],vals['margin_B']
            state=('tie' if x == 0 or y == 0 else 'RA'[int(x>0)]+'RA'[int(y>0)])
            assert r['terminal']==state
            assert vals['reversed']<=vals['sustained']
            assert vals['robust']==vals['br']==(not vals['holes'])
            assert math.isclose(vals['uniform'],1-vals['holes']/15)
            for col in ['uniform','heldout','br']:
                assert math.isclose(sum(vals[col+s] for s in ['', '_single','_both']),1)
                assert vals[col+'_buyers']==vals[col+'_A']*2==vals[col+'_B']*2
                assert math.isclose(vals[col+'_buyers']+vals[col+'_profit'],1950+50*vals[col])
            idx=(orient.index(k),states.index(r['initial']),arms.index(r['arm']))
            acc[idx][:,block]+=list(vals.values())
            counts[idx][block]+=1
assert n==12800 and np.all(counts==counts[:,:,:1,:])
print('outcomes validated',n*10,'AA transitions joint',changes,flush=True)
with (root/'paired_endpoints.csv').open() as f:
    assert changes == {r['C']+r['E']+r['L']: int(r['initially_AA']) for r in csv.DictReader(f)}

# Recreate each draw one at a time, retaining repeated block indices.
W=np.zeros((20_000,800),dtype=np.uint8)
rng=np.random.default_rng(91000000)
for w in W:
    count=np.bincount(rng.choice(800,size=800),minlength=800)
    assert count.max()<=255
    w[:]=count
coeff={name:np.eye(10)[j] for j,name in enumerate(arms)}
for a in ['', 'K','H']:
    for x,y in ['EC','EL','LC']:
        coeff[a+x+'-'+a+y]=coeff[a+x]-coeff[a+y]
coeff['high_minus_standard']=coeff['HE-HC']-coeff['E-C']
coeff['high_timing_shift']=coeff['HE-HL']-coeff['E-L']
actual={}
for table in ['summary','transitions']:
    n=0
    with (root/(table+'.csv')).open() as f:
        for r in csv.DictReader(f):
            key=tuple(r[x] for x in ('orientation','initial','comparison'))+(r.get('terminal',r.get('metric')),)
            row=tuple(float(s) if s else None for s in list(r.values())[4:])
            if table=='summary':
                assert key not in actual
                actual[key]=row
            else: assert row==actual[key]
            n+=1
    print(table,n)
    assert n==(3*21*(2*35+4*5) if table=='summary' else 3*10*5*5)

# Recalculate ratios separately for each conditioning set.
for o in orient:
    nums=acc.sum(axis=0) if o=='pooled' else acc[orient.index(o)]
    dens=counts.sum(axis=0) if o=='pooled' else counts[orient.index(o)]
    for g in groups:
        s=nums.sum(axis=0) if g=='all' else nums[states.index(g)]
        n=dens.sum(axis=0)[0] if g=='all' else dens[states.index(g),0]
        samples=W@n
        names=fields if g in ('all','AA') else states
        total=n.sum()
        for label,c in coeff.items():
            series=np.einsum('a,amb->bm',c,s[:,:len(names)])
            lows=np.zeros(len(names)); highs=lows.copy()
            take=series.any(axis=0)
            if take.any() and samples.min():
                values=np.empty((20_000,take.sum()))
                data=np.ascontiguousarray(series[:,take])
                for start in range(0,20_000,250):
                    ix=slice(start,start+250)
                    values[ix]=(W[ix]@data)/samples[ix,None]
                lows[take],highs[take]=np.percentile(values,[2.5,97.5],axis=0)
            for j,name in enumerate(names):
                key=(o,g,label,name)
                row=actual.pop(key)
                x=series[:,j]
                point=x.sum()/total if total else None
                sigma=np.std((x-point*n)/n.mean(),ddof=1) if total else None
                se=sigma/math.sqrt(800) if total else None
                span=1.9599639845400536*se if total else None
                target=[x.sum(),total,point,lows[j] if samples.min() else None,highs[j] if samples.min() else None,se,sigma,point-span if total else None,point+span if total else None,(n>0).sum(),(samples==0).sum()]
                for i,(a,b) in enumerate(zip(row,target)):
                    assert a==b or math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-9),(key,i,a,b)
    print('verified',o,'peak RSS kB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
assert not actual
print('PASS')
