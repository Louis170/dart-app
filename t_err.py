import json,sys
sys.path.insert(0,'ml');from t_lab import reg
b=sys.argv[1];M=json.load(open(b+'.raw.json'));L=[l for l in open(b+'.txt').read().split('\n') if l and l[0].isdigit()];D=[(float(l.split()[0]),*map(float,l.split()[2:5])) for l in L if ' DART ' in l]
ev=[e for m in M for e in m[1]]+[[1e9,0,0]]
for a,q in zip(ev,ev[1:]):
    c=[d for d in D if a[0]<=d[0]<q[0]]
    if not c or reg(*c[0][1:3])!=reg(*a[1:]) or len(c)>1:print([round(v,1) for v in a],reg(*a[1:]),'->',[(d[0],d[1],d[2],reg(*d[1:3]),d[3]) for d in c]);
    if not c:
        k=[l for l in L if a[0]-.2<=float(l.split()[0])<a[0]+1.8];print('\n'.join(k[::2])[:1100])
