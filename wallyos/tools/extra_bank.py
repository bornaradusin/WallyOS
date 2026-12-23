#!/usr/bin/env python3
"""Rebuild Wally_WireOS_extra.bnk: WireOS-only objects; shared children of WireOS-only parents are cloned under new IDs."""
import sys, os, re, struct, json, collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from merge_banks import chunks, pack, hirc_parse, hirc_pack, fnv1, W, V, OUT
SKIP={"Init.bnk","Victor_VO.bnk"}
def didx(d): return [struct.unpack_from("<III",d,i) for i in range(0,len(d),12)]
# children per object from the wwiser dump of the WireOS banks
kids=collections.defaultdict(list); cur=None
for line in open(os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos") + "/banks-work/wireos/all.txt",errors="replace"):
    m=re.search(r"sid\s+ulID = (\d+)$",line.rstrip())
    if m: cur=int(m.group(1)); continue
    m=re.search(r"(?:ulChildID|ChildID) = (\d+)",line)
    if m and cur: kids[cur].append(int(m.group(1)))
vobj=set(); vmedia=set()
for f in os.listdir(V):
    if f.endswith(".bnk"):
        c=dict(chunks(open(os.path.join(V,f),"rb").read()))
        if b"HIRC" in c: vobj|={i for i,_ in hirc_parse(c[b"HIRC"])}
        if b"DIDX" in c: vmedia|={m for m,_,_ in didx(c[b"DIDX"])}
for f in ("Init.bnk","Wally_TTS.bnk"):
    vobj|={i for i,_ in hirc_parse(dict(chunks(open(os.path.join(OUT,f),"rb").read()))[b"HIRC"])}
wall={}; media={}; bk=None
for f in sorted(os.listdir(W)):
    if not f.endswith(".bnk") or f in SKIP: continue
    c=dict(chunks(open(os.path.join(W,f),"rb").read()))
    if f=="Victor_SFX.bnk": bk=bytearray(c[b"BKHD"])
    if b"HIRC" not in c: continue
    for i,r in hirc_parse(c[b"HIRC"]): wall.setdefault(i,r)
    if b"DIDX" in c:
        for m,off,sz in didx(c[b"DIDX"]):
            media.setdefault  # keep all: prefetch clips must sit in the same pack as their sound
            media.setdefault(m,c[b"DATA"][off:off+sz])
U32=lambda x: struct.pack("<I",x)
def newid(i): return fnv1("wally_w_%d"%i)
out=collections.OrderedDict((i,bytearray(r)) for i,r in wall.items() if i not in vobj)
# ---- Alexa (removed from WallyOS): leave out its events and every object and sound that only they use.
#      The mic mute on/off sounds sit in Anki's Alexa folder but are the mute sounds, so they stay.
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEEP_ALEXA_FOLDER={"Play__Robot_Vic_Alexa__Sfx_Sml_State_Privacy_Mode_On","Play__Robot_Vic_Alexa__Sfx_Sml_State_Privacy_Mode_Off"}
info=json.load(open(REPO+"/EXTERNALS/victor-audio-assets/metadata/Victor_Linux/SoundbanksInfo.json"))["SoundBanksInfo"]
alexa_ev={fnv1(e["Name"]) for b in info["SoundBanks"] for e in b.get("IncludedEvents",[])
          if "alexa" in e["Name"].lower() and e["Name"] not in KEEP_ALEXA_FOLDER}
vall={}
for f in os.listdir(V):
    if f.endswith(".bnk"):
        c=dict(chunks(open(os.path.join(V,f),"rb").read()))
        if b"HIRC" in c:
            for i,r in hirc_parse(c[b"HIRC"]): vall.setdefault(i,r)
allo=dict(vall)
for i,r in wall.items(): allo.setdefault(i,r)
def reach(roots):
    seen=set(); st=list(roots)
    while st:
        i=st.pop()
        if i in seen: continue
        seen.add(i); r=allo.get(i)
        if r is None: continue
        if r[0]==4: st+=list(struct.unpack_from("<%dI"%r[9],r,10))      # event -> actions
        elif r[0]==3: st.append(struct.unpack_from("<I",r,11)[0])       # action -> target
        st+=kids.get(i,[])
    return seen
events=[i for i,r in allo.items() if r[0]==4]
kept=reach([e for e in events if e not in alexa_ev])
alexa_only=reach([e for e in events if e in alexa_ev])-kept
grew=True
while grew:                                    # containers left empty by the above go too
    grew=False
    for i in list(out):
        if i not in alexa_only and i not in kept and kids.get(i) and all(c in alexa_only for c in kids[i]):
            alexa_only.add(i); grew=True
src=lambda r: struct.unpack_from("<I",r,14)[0]   # sound -> its media id
alexa_media={src(allo[i]) for i in alexa_only if i in allo and allo[i][0]==2}
alexa_media-={src(r) for i,r in allo.items() if r[0]==2 and i not in alexa_only}
for i in alexa_only: out.pop(i,None)
for m in alexa_media: media.pop(m,None)
print("Alexa left out: objects",len(alexa_only),"| sounds",len(alexa_media))
clones={}
def clone(i, parent_old, parent_new):
    """Clone WireOS object i (and its subtree) under a new id, reparented from parent_old to parent_new."""
    if i in clones: return clones[i]
    nid=newid(i); clones[i]=nid; r=bytearray(wall[i])
    struct.pack_into("<I",r,5,nid)
    k=r.find(U32(parent_old),9)
    if k>0: r[k:k+4]=U32(parent_new)
    for c in kids.get(i,[]):
        if c in wall:
            cn=clone(c,i,nid); r=bytearray(bytes(r).replace(U32(c),U32(cn)))
    out[nid]=r; return nid
changed=0
for p in list(out.keys()):
    for c in kids.get(p,[]):
        if c in vobj and c in wall:
            cn=clone(c,p,p); out[p]=bytearray(bytes(out[p]).replace(U32(c),U32(cn))); changed+=1
print("WireOS-only objects:",len([i for i in wall if i not in vobj]),"| shared children cloned:",changed,"| clone objects:",len(clones))
struct.pack_into("<I",bk,4,fnv1("Wally_WireOS_extra")); ch=[(b"BKHD",bytes(bk))]
di=b""; da=b""
for m,blob in media.items():
    da+=b"\0"*((-len(da))%16); di+=struct.pack("<III",m,len(da),len(blob)); da+=blob
# Wwise needs children before parents: sort by type, then containers by height in the tree
for k,v in list(kids.items()):
    if k in clones: kids[clones[k]]=[clones.get(c,c) for c in v]
H={}
def height(i,stack=()):
    if i in H: return H[i]
    h=0
    for c in kids.get(i,[]):
        if c in out and c not in stack: h=max(h,1+height(c,stack+(i,)))
    H[i]=h; return h
TYPE_ORDER={17:0,1:1,2:2,5:3,6:3,9:3,7:3,11:3,3:5,4:6}
items=sorted(out.items(), key=lambda kv:(TYPE_ORDER.get(kv[1][0],4), height(kv[0]) if kv[1][0] in (5,6,7,9,11) else 0))
ch+=[(b"DIDX",di),(b"DATA",da),(b"HIRC",hirc_pack([(i,bytes(r)) for i,r in items]))]
open(os.path.join(OUT,"Wally_WireOS_extra.bnk"),"wb").write(pack(ch))
S=os.environ.get("WALLYOS_ROOT", "/mnt/media/builder/projects/wallyos") + "/banks-work/sound-test"
for f in os.listdir(S):
    if f.startswith(("Wally_X_","Wally_T_")): os.remove(os.path.join(S,f))
gone=0
for d,_,fs in os.walk(S):                      # Alexa's streamed sound files
    for f in fs:
        if f.endswith(".wem") and f[:-4].isdigit() and int(f[:-4]) in alexa_media: os.remove(os.path.join(d,f)); gone+=1
print("Alexa sound files removed:",gone)
import shutil; shutil.copy2(os.path.join(OUT,"Wally_WireOS_extra.bnk"),S)
d=json.load(open(S+"/SoundbankBundleInfo.json")); d=[x for x in d if not x["soundbank_name"].startswith(("Wally_X_","Wally_T_","Wally_WireOS"))]
d.append({"bundle_name":"Wally_WireOS_extra","language":"SFX","path":"Wally_WireOS_extra.bnk","soundbank_name":"Wally_WireOS_extra"})
json.dump(d,open(S+"/SoundbankBundleInfo.json","w")); print("bundle:",[x["soundbank_name"] for x in d][-3:])
