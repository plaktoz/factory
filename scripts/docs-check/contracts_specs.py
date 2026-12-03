import re,sys,pathlib,json
root=pathlib.Path(sys.argv[1])/'openspec/specs'
mods={}
for f in sorted(root.glob('*/spec.md'), key=lambda p: int(re.search(r'module:\s*(\d+)', p.read_text()).group(1)) if re.search(r'module:\s*(\d+)', p.read_text()) else 999):
    t=f.read_text()
    m=re.search(r'^module:\s*(\S+)',t,re.M)
    if not m: continue
    key=m.group(1).upper().lstrip('0')
    defs=set(re.findall(r'^\s*(?:async )?def (\w+)\(',t,re.M))|set(re.findall(r'^\s*class (\w+)',t,re.M))
    mods[key]=(f.name,t,defs)
# depends-on blocks
out=[]; checked=[]; unknown=[]
for key,(fn,t,defs) in mods.items():
    m=re.search(r'\*\*Depends on:\*\*(.*?)(?:\n- \*\*Writes|\n- \*\*Run)',t,re.S)
    if not m: out.append((key,'NO Depends-on block','')); continue
    block=m.group(1)
    for line in re.findall(r'(?:^|\n)\s*(?:- )?(\w+[A-Za-z]?)\s*:\s*([^\n]+)',block):
        up,names=line
        up=up.upper()
        up={'6A':'6','6B':'6'}.get(up,up)
        checked.append((key,up))
        if up not in mods: unknown.append((key,up)); continue
        for n in re.findall(r'`(\w+)`',names):
            if n not in mods[up][2]:
                out.append((key,f'depends on {up}.{n}',f'{up} defines no `{n}`'))
for o in out: print(*o,sep=' | ')
print('edges checked',len(checked),'unknown upstream',sorted(set(unknown)))
print('modules',sorted(mods, key=lambda k:(int(re.sub(r'\D','',k) or 0),k)))
for k,(fn,t,d) in sorted(mods.items(), key=lambda kv: (int(re.sub(r'\D','',kv[0]) or 0), kv[0])): print(k,len(d),'defs')
