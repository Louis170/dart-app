import json,sys,io,contextlib,numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from t_louis import *
RR=(7.0,16.2,97.2,106.9,162.,172.3)
def reg2(x,y,R=RR):
    r=np.hypot(x,y)
    if r<=R[0]:return 'D25'
    if r<=R[1]:return 'S25'
    if r>R[5]:return 'M'
    n=O[int(((np.degrees(np.arctan2(x,y))+369)%360)//18)%20];return ('T' if R[2]<=r<=R[3] else 'D' if r>=R[4] else 'S')+str(n)
O=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];J={k:json.load(open(D+k+'.json')) for k in keys()}
def user(k):return reg(J[k]['x'],J[k]['y'])     # so hat es die App (alte Ringe) gezaehlt und Louis stehen lassen oder gesetzt
def ev(R,only=None,f=reg2):
    n=[0,0,0,0];bad=[]
    for k,v in R.items():
        if only and not only(k):continue
        g=v is not None and f(*v[:2])==user(k);q=J[k]['fixed'];n[2*q]+=1;n[2*q+1]+=g
        if not g:bad.append(k)
    return f'unkorrigiert {n[1]}/{n[0]}, korrigiert {n[3]}/{n[2]}, gesamt {(n[1]+n[3])/(n[0]+n[2]):.3f}',bad
if __name__=='__main__':
    for f in sys.argv[1:]:
        R=json.load(open(f))
        for nm,g in(('alte Ringe',reg),('neue Ringe',reg2)):print(f,nm,'| alle',ev(R,None,g)[0],'| Test',ev(R,lambda k:int(k)>=985870000,g)[0])
    if len(sys.argv)==2:
        for k in ev(R)[1]:
            if not J[k]['fixed']:v=R[k];print(k,'Netz',v and (v[:3],reg2(*v[:2])),'gezaehlt',user(k),(round(J[k]['x'],1),round(J[k]['y'],1)))
