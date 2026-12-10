import os, sys
_BOT=os.environ.get('MAKEFUN_BOT_DIR') or os.path.dirname(os.path.abspath(__file__))
_T=open(os.path.join(_BOT,'tables.bin'),'rb').read()
_mv=memoryview(_T)
TABS=[_mv[0:65536],_mv[65536:131072],_mv[131072:196608],_mv[196608:200704],_mv[200704:266240],_mv[266240:331776],_mv[331776:397312],_mv[397312:401408]]
NG=8
TG=[[], [(0, 0, 0), (1, 4, 0)], [(0, 0, 4), (1, 5, 0)], [(0, 0, 8), (1, 6, 0)], [(0, 0, 12), (1, 7, 0)], [(0, 1, 0), (1, 4, 4)], [(0, 1, 4), (1, 5, 4)], [(0, 1, 8), (1, 6, 4)], [(0, 1, 12), (1, 7, 4)], [(0, 2, 0), (1, 4, 8)], [(0, 2, 4), (1, 5, 8)], [(0, 2, 8), (1, 6, 8)], [(0, 2, 12), (1, 7, 8)], [(0, 3, 0), (1, 4, 12)], [(0, 3, 4), (1, 5, 12)], [(0, 3, 8), (1, 6, 12)]]
GOALP=0
for _p in range(16): GOALP|=(_p+1 if _p<15 else 0)<<((15-_p)<<2)
def _build_moves():
    raw=[]
    for bp in range(16):
        r,c=bp>>2,bp&3; ms=[]; shb=(15-bp)<<2
        for step,ch in ((4,'D'),(-1,'L'),(1,'R'),(-4,'U')):
            np_=bp+step
            if np_<0 or np_>15 or (step in (-1,1) and (np_>>2)!=r): continue
            shn=(15-np_)<<2; combos=[]
            for t in range(16):
                if t==0:
                    combos.append((0,TABS[0],0,0,TABS[0],0,0)); continue
                (_p0,g0,sh0),(_p1,g1,sh1)=TG[t]
                combos.append(((t<<shb)|(t<<shn),TABS[g0],g0,(bp-np_)<<sh0,TABS[g1],g1,(bp-np_)<<sh1))
            ms.append([np_,ch,shn,tuple(combos),None])
        raw.append(ms)
    moves2=[]
    for bp in range(16):
        per=[]
        for pb in range(-1,16):
            per.append(tuple(e for e in raw[bp] if e[0]!=pb))
        moves2.append(per)
    for bp in range(16):
        for e in raw[bp]:
            e[4]=moves2[e[0]][bp+1]
    return moves2
MOVES2=_build_moves()
def solve(board):
    bp=0; packed=0; KV=[0]*NG
    for p in range(16):
        t=board[p]; packed|=t<<((15-p)<<2)
        if t==0: bp=p
        else:
            (_p0,g0,sh0),(_p1,g1,sh1)=TG[t]
            KV[g0]+=p<<sh0; KV[g1]+=p<<sh1
    if packed==GOALP: return ''
    for g in range(NG):
        KV[g]|=TABS[g][KV[g]]<<20
    s0=sum(KV[g]>>20 for g in range(0,4)); s1=sum(KV[g]>>20 for g in range(4,8))
    path=['']*64; tt={}
    def dfs(moves,g,packed,bound,s0,s1,KV=KV,path=path,tt=tt,ttget=tt.get,GOALP=GOALP):
        ng=g+1; budget_r=bound-ng; nb=1<<30
        for np_,ch,sh,combos,cmoves in moves:
            pkx,t0,g0,d0,t1,g1,d1=combos[(packed>>sh)&15]
            npacked=packed^pkx
            if npacked==GOALP:
                path[g]=ch; return ng
            if ttget(npacked,-1)>=budget_r: continue
            kv0=KV[g0]; nv0=t0[(kv0&65535)+d0]; ns0=s0-(kv0>>20)+nv0
            kv1=KV[g1]; nv1=t1[(kv1&65535)+d1]; ns1=s1-(kv1>>20)+nv1
            h=ns0 if ns0>=ns1 else ns1
            f=ng+h
            if f>bound:
                if f<nb: nb=f
                continue
            if budget_r>2: tt[npacked]=budget_r
            path[g]=ch
            KV[g0]=((kv0&65535)+d0)|(nv0<<20); KV[g1]=((kv1&65535)+d1)|(nv1<<20)
            r=dfs(cmoves,ng,npacked,bound,ns0,ns1)
            KV[g0]=kv0; KV[g1]=kv1
            if r<=bound: return r
            if r<nb: nb=r
        return nb
    bound=s0 if s0>=s1 else s1
    while True:
        tt[packed]=bound
        r=dfs(MOVES2[bp][0],0,packed,bound,s0,s1)
        if r<=bound: return ''.join(path[:r])
        bound=r
def main():
    if len(sys.argv)>2:
        inpath,outpath=sys.argv[1],sys.argv[2]
    else:
        in_dir=os.environ.get('MAKEFUN_INPUT_DIR','/input')
        out_dir=os.environ.get('MAKEFUN_OUTPUT_DIR','/output')
        names=[n for n in os.listdir(in_dir) if n.endswith('.in')]
        inpath=in_dir+'/'+names[0]; outpath=out_dir+'/'+names[0][:-3]+'.out'
    with open(inpath,'rb') as fh: data=fh.read()
    nums=list(map(int,data.split()))
    if nums and len(nums)==1+16*nums[0]:
        boards=[nums[1+16*i:17+16*i] for i in range(nums[0])]
    else:
        boards=[nums[16*i:16*i+16] for i in range(len(nums)//16)]
    cache={}
    for b in boards:
        k=bytes(b)
        if k not in cache: cache[k]=solve(b)
    out=[cache[bytes(b)] for b in boards]
    os.makedirs(os.path.dirname(outpath) or '.',exist_ok=True)
    with open(outpath,'w') as fh: fh.write('\n'.join(out)+('\n' if out else ''))
    os.chmod(outpath,0o644)
if __name__=='__main__': main()
