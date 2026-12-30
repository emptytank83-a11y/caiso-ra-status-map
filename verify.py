import collections,xl
res={}
for y in (2024,2025):
    for _,rows in xl.sheets(f"tpd{y}.xlsx"):
        for r in rows:
            r+=['']*5
            if r[2].strip() in list('ABCD'):
                pct = (1 if r[3].startswith('FCDS') else float(r[4] or 0)) if y==2024 else float(r[4] or 0)
                res.setdefault((r[1].split('\n')[0].strip()),{}).setdefault(y,[]).append(pct)
for n,rows in xl.sheets('publicqueuereport.xlsx'):
    if 'Withdrawn' in n: continue
    h={k.replace('\n',' '):i for i,k in enumerate(rows[3])}
    st=h['Full Capacity, Partial or Energy Only (FC/P/EO)']
    c=collections.Counter(); ex=[]
    for r in rows[4:]:
        r+=['']*(len(rows[3])-len(r))
        if r[st] not in ('Full Capacity','Partial Capacity'): continue
        q=r[h['Queue Position']]; g=r[h.get('TPD Allocation Group',0)] if 'TPD Allocation Group' in h else ''
        pct=r[h['TPD Allocation Percentage']] if 'TPD Allocation Percentage' in h else ''
        yr=float(r[h['Queue Date']] or 0)
        c[(r[st], 'group' if g else 'nogroup', 'pct' if pct else 'nopct', 'applied2023+' if yr>44927 else 'older')]+=1
        if 2025 in res.get(q,{}) and not any(res[q][2025]) and 2024 not in res.get(q,{}): ex.append((q,r[0],r[st],g,pct))
    print(n); [print('  ',k,v) for k,v in sorted(c.items())]
    print('  FC/P in queue report but got 0 in 2025 and not a 2024 winner:',len(ex),ex[:12])
