import json,sys
man=sys.argv[1]; d=json.load(open(man)); have={e["name"] for e in d}
for f in sys.argv[2:]:
    c=json.load(open(f)); name=next(iter(c)); kf=c[name]
    length=max(int(k.get("triggerTime_ms",0))+int(k.get("durationTime_ms",0)) for k in kf)
    if name not in have: d.append({"name":name,"length_ms":length}); have.add(name); print("manifest +=",name,length)
json.dump(d,open(man,"w"))
