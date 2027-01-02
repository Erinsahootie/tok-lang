#!/usr/bin/env python3
# Minimal markdown->PDF renderer (built-in Helvetica/Courier), exact pagination.
import re,sys,pathlib,textwrap
src=pathlib.Path(sys.argv[1]).read_text().splitlines()
pages=[]; cur=[]; y=0
# page: Letter, margins; lines per page variable by font size handled as units (1 unit ~12pt)
MAX=52
def newpage():
 global cur,y
 pages.append(cur); cur=[]; y=0
def add(text,font,size,leading=1.0,space_before=0):
 global y
 if y+space_before+leading>MAX: newpage()
 y+=space_before
 cur.append((y,text,font,size)); y+=leading
def esc(s): return s.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
def clean(s):
 s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s)
 s=s.replace('**','').replace('`','')
 s=re.sub(r'(?<!\w)\*([^*]+)\*(?!\w)',r'\1',s)
 return s.encode('latin-1','replace').decode('latin-1')
in_code=False
for raw in src:
 line=raw.rstrip()
 if line.startswith('```'):
  in_code=not in_code; add('', 'Courier',9,0.5); continue
 if in_code:
  # wrap long code at 92 chars with hanging indent
  chunks=[line[i:i+92] for i in range(0,max(len(line),1),92)] or ['']
  for c in chunks: add(c,'Courier',8.5,0.92)
  continue
 if line.startswith('# '): 
  if cur: newpage()
  for w in textwrap.wrap(clean(line[2:]),52): add(w,'Helvetica-Bold',20,1.8)
  add('','Helvetica',11,1); continue
 if line.startswith('## '):
  for w in textwrap.wrap(clean(line[3:]),62): add(w,'Helvetica-Bold',15,1.45,0.8)
  continue
 if line.startswith('### '):
  for w in textwrap.wrap(clean(line[4:]),72): add(w,'Helvetica-Bold',12.5,1.25,0.6)
  continue
 if line.startswith('#### '):
  for w in textwrap.wrap(clean(line[5:]),80): add(w,'Helvetica-Bold',11,1.1,0.4)
  continue
 if not line.strip(): add('','Helvetica',11,0.55); continue
 if line.strip()=='---': add('_'*72,'Helvetica',9,0.9,0.3); continue
 # tables: render as monospace, truncated wrap
 if line.lstrip().startswith('|'):
  for c in [line[i:i+96] for i in range(0,len(line),96)]: add(clean(c),'Courier',7.5,0.85)
  continue
 indent=0; text=line
 m=re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)',line)
 if m: indent=2; text=m.group(2)+' '+m.group(3)
 elif line.startswith('> '): indent=3; text=line[2:]
 for w in textwrap.wrap(clean(text),88-indent) or ['']:
  add(' '*indent+w,'Helvetica',10.5,1.02)
if cur: pages.append(cur)
# Build PDF
objs=[]; 
def obj(b):
 if isinstance(b,str): b=b.encode('latin-1','replace')
 objs.append(b); return len(objs)
font_h=obj('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
font_hb=obj('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>')
font_c=obj('<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>')
page_ids=[]
for i,page in enumerate(pages,1):
 stream=[]
 for (yy,text,font,size) in page:
  if not text: continue
  f={'Helvetica':'F1','Helvetica-Bold':'F2','Courier':'F3'}[font]
  stream.append(f'BT /{f} {size} Tf 54 {792-54-yy*12:.1f} Td ({esc(text)}) Tj ET')
 stream.append(f'BT /F1 9 Tf 290 36 Td ({i}) Tj ET')
 data='\n'.join(stream).encode('latin-1','replace')
 cid=obj(b'<< /Length '+str(len(data)).encode()+b' >>\nstream\n'+data+b'\nendstream')
 pid=obj(f'<< /Type /Page /Parent PAGES /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_h} 0 R /F2 {font_hb} 0 R /F3 {font_c} 0 R >> >> /Contents {cid} 0 R >>')
 page_ids.append(pid)
pages_id=obj('<< /Type /Pages /Kids ['+' '.join(f'{p} 0 R' for p in page_ids)+f'] /Count {len(page_ids)} >>')
# patch parent refs
objs=[o.replace(b'PAGES',str(pages_id).encode()) for o in objs]
cat=obj(f'<< /Type /Catalog /Pages {pages_id} 0 R >>')
out=bytearray(b'%PDF-1.4\n'); offsets=[]
for i,o in enumerate(objs,1):
 offsets.append(len(out)); out+=f'{i} 0 obj\n'.encode()+o+b'\nendobj\n'
xref=len(out); out+=f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode()
for off in offsets: out+=f'{off:010d} 00000 n \n'.encode()
out+=f'trailer\n<< /Size {len(objs)+1} /Root {cat} 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
pathlib.Path(sys.argv[2]).write_bytes(out)
print('pages',len(pages),'bytes',len(out))
