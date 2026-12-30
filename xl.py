import zipfile,re,xml.etree.ElementTree as E
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def sheets(f):
    z=zipfile.ZipFile(f)
    ss=[''.join(t.text or '' for t in s.iter(N+'t')) for s in E.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
    names=[s.get('name') for s in E.fromstring(z.read('xl/workbook.xml')).iter(N+'sheet')]
    for i,n in enumerate(names,1):
        rows=[]
        for r in E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).iter(N+'row'):
            d={}
            for c in r.iter(N+'c'):
                col=0
                for ch in re.match('[A-Z]+',c.get('r')).group(): col=col*26+ord(ch)-64
                v=c.find(N+'v'); t=c.get('t')
                val=ss[int(v.text)] if t=='s' and v is not None else v.text if v is not None else ''.join(x.text or '' for x in c.iter(N+'t'))
                d[col-1]=val
            rows.append([d.get(k,'') for k in range(max(d,default=-1)+1)])
        yield n,rows
