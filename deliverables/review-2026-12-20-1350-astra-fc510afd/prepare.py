import sys,subprocess,json,hashlib,pathlib,datetime
P=pathlib.Path
d,prev=map(P,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a):return subprocess.check_output(a).decode('utf8')
M=dict(branch=cmd('git','branch','--show-current').strip(),head=cmd('git','rev-parse','HEAD').strip(),dirty=(d/'initial-status.txt').read_text().splitlines(),date='2026-12-20',worktree=str(P.cwd()),extraction='pdftotext -enc UTF-8; split by form feed',baseline=str(prev),model='gpt-6.3-astra',effort='xhigh',adjustments='Same profiles and rubric. Updated PDF page and line counts. Read-only text only. No internal score, no Claude. Temperature unspecified.')
for name,p in [('submitted',d/'submitted.pdf'),('rebuilt',d/'build/main.pdf'),('clean',d/'clean.pdf')]:
 pages=cmd('pdftotext','-enc','UTF-8',str(p),'-').split('\f')
 if not pages[-1].strip():pages.pop()
 print(name,sha(p),len(pages),pages[8][:75],[(i,s) for s in ['Discussion and Conclusion','Limitations','References'] for i,page in enumerate(pages,1) if s in page][:7])
 assert len(pages)==38 and all(x.strip() for x in pages) and 'Limitations' in pages[8]
 M[name]=dict(sha256=sha(p),pages=len(pages))
M['rebuild_match']=M['rebuilt']==M['submitted']
paper='\n\n'.join(f'===== PDF page {i} of 38 =====\n\n{x.strip()}' for i,x in enumerate(pages,1))+'\n'
(d/'paper.txt').write_text(paper,encoding='utf8',newline='\n')
M['lines']=len(paper.splitlines())
print(M['lines'])
for i in range(1,4):
 f=f'brief-r{i}.txt'
 (d/f).write_text((prev/f).read_text(encoding='utf8').replace('36 pages','38 pages').replace('of 36','of 38').replace('4874 lines',str(M['lines'])+' lines'),encoding='utf8')
M['files']={p.name:sha(p) for p in d.glob('*.txt')}
(d/'manifest.json').write_text(json.dumps(M,indent=2))
