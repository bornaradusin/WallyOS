#!/usr/bin/env python3
"""WallyOS sound-bank merge: Viccyware banks + WireOS voice (Wwise bank v128)."""
import struct, sys, os, json
W=os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos") + "/banks-work/wireos"; V=os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos") + "/banks-work/viccy"
OUT=os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos") + "/banks-work/merged"
def fnv1(s):
    h=2166136261
    for c in s.lower().encode(): h=(h*16777619)&0xFFFFFFFF; h^=c
    return h
NEW_BUS=fnv1("Wally_TTS_Bus"); NEW_BANK=fnv1("Wally_TTS"); VOICE_BUS=1731724381; TTS_SWITCH=25991609
def chunks(b):
    i=0; out=[]
    while i+8<=len(b):
        tag=b[i:i+4]; s=struct.unpack_from("<I",b,i+4)[0]; out.append([tag,b[i+8:i+8+s]]); i+=8+s
    assert i==len(b); return out
def pack(chs): return b"".join(t+struct.pack("<I",len(d))+d for t,d in chs)
# ---- HIRC
def hirc_parse(d):
    n=struct.unpack_from("<I",d,0)[0]; j=4; objs=[]
    for _ in range(n):
        s=struct.unpack_from("<I",d,j+1)[0]; raw=d[j:j+5+s]; objs.append((struct.unpack_from("<I",raw,5)[0],raw)); j+=5+s
    assert j==len(d); return objs
def hirc_pack(objs): return struct.pack("<I",len(objs))+b"".join(r for _,r in objs)
# ---- INIT (plugin list, v128: u32 id, u32 strlen, str)
def init_parse(d):
    n=struct.unpack_from("<I",d,0)[0]; j=4; out=[]
    for _ in range(n):
        pid,ln=struct.unpack_from("<II",d,j); out.append((pid,d[j:j+8+ln])); j+=8+ln
    assert j==len(d); return out
def init_pack(items): return struct.pack("<I",len(items))+b"".join(r for _,r in items)
# ---- STMG (v128)
def stmg_parse(d):
    j=0; hdr=d[0:8]; j=8
    def rd(fmt):
        nonlocal j; v=struct.unpack_from(fmt,d,j); j+=struct.calcsize(fmt); return v
    sg=[]; (n,)=rd("<I")
    for _ in range(n):
        st=j; gid,tt,nt=rd("<III"); j+=12*nt; sg.append((gid,d[st:j]))
    sw=[]; (n,)=rd("<I")
    for _ in range(n):
        st=j; gid,rid=rd("<II"); rd("<B"); (sz,)=rd("<I"); j+=12*sz; sw.append((gid,d[st:j]))
    rp=[]; (n,)=rd("<I")
    for _ in range(n):
        st=j; (rid,)=rd("<I"); j+=4+4+4+4+1; rp.append((rid,d[st:j]))
    tx=[]; (n,)=rd("<I")
    for _ in range(n):
        st=j; (tid,)=rd("<I"); j+=24; tx.append((tid,d[st:j]))
    assert j==len(d),(j,len(d)); return hdr,sg,sw,rp,tx
def stmg_pack(hdr,sg,sw,rp,tx):
    return hdr+b"".join(struct.pack("<I",len(L))+b"".join(r for _,r in L) for L in (sg,sw,rp,tx))
def union(a,b): ids={i for i,_ in a}; return list(a)+[(i,r) for i,r in b if i not in ids]
def main():
    # ---- self-test: every source bank round-trips byte-identically
    for d in (W,V):
        for f in os.listdir(d):
            if not f.endswith(".bnk"): continue
            b=open(os.path.join(d,f),"rb").read(); chs=chunks(b)
            for c in chs:
                if c[0]==b"HIRC": assert hirc_pack(hirc_parse(c[1]))==c[1],f
                if c[0]==b"INIT": assert init_pack(init_parse(c[1]))==c[1],f
                if c[0]==b"STMG": assert stmg_pack(*stmg_parse(c[1]))==c[1],f
            assert pack(chs)==b,f
    print("self-test: all source banks round-trip byte-identically")
    # ---- merged Init.bnk
    wI=dict((t,d) for t,d in chunks(open(W+"/Init.bnk","rb").read()))
    vchs=chunks(open(V+"/Init.bnk","rb").read())
    out=[]
    for t,d in vchs:
        if t==b"INIT": d=init_pack(sorted(union(init_parse(d),init_parse(wI[b"INIT"]))))
        elif t==b"STMG":
            vh,vsg,vsw,vrp,vtx=stmg_parse(d); wh,wsg,wsw,wrp,wtx=stmg_parse(wI[b"STMG"])
            d=stmg_pack(vh,union(vsg,wsg),union(vsw,wsw),union(vrp,wrp),union(vtx,wtx))
        elif t==b"HIRC":
            vo=hirc_parse(d); wo=hirc_parse(wI[b"HIRC"]); objs=union(vo,wo)
            wbus=dict(wo)[VOICE_BUS]; nb=bytearray(wbus); struct.pack_into("<I",nb,5,NEW_BUS)
            assert NEW_BUS not in dict(objs); objs.append((NEW_BUS,bytes(nb))); d=hirc_pack(objs)
            print(f"Init HIRC: Viccyware {len(vo)} + WireOS-only {len(objs)-len(vo)-1} + Wally voice bus {NEW_BUS} = {len(objs)}")
        out.append((t,d))
    os.makedirs(OUT,exist_ok=True)
    open(OUT+"/Init.bnk","wb").write(pack(out))
    # ---- Wally_TTS.bnk (WireOS voice bank, renamed, routed to the Wally voice bus)
    chs=chunks(open(W+"/Victor_VO.bnk","rb").read()); new=[]
    for t,d in chs:
        if t==b"BKHD": d=bytearray(d); old=struct.unpack_from("<I",d,4)[0]; struct.pack_into("<I",d,4,NEW_BANK); d=bytes(d); print("bank id",old,"->",NEW_BANK)
        if t==b"HIRC":
            objs=[]
            for i,r in hirc_parse(d):
                if i==TTS_SWITCH:
                    k=r.find(struct.pack("<I",VOICE_BUS)); assert k>0 and r.find(struct.pack("<I",VOICE_BUS),k+1)<0
                    r=r[:k]+struct.pack("<I",NEW_BUS)+r[k+4:]; print("voice switch container rerouted to Wally voice bus")
                objs.append((i,r))
            d=hirc_pack(objs)
        new.append((t,d))
    open(OUT+"/Wally_TTS.bnk","wb").write(pack(new))
    print("written:",sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
