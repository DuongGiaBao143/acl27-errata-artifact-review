import sys,subprocess,json,hashlib,pathlib,re
P=pathlib.Path
d,prev=map(P,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a):return subprocess.check_output(a).decode('utf8')
M=dict(branch=cmd('git','branch','--show-current').strip(),head=cmd('git','rev-parse','HEAD').strip(),dirty=(d/'initial-status.txt').read_text().splitlines(),date='2026-12-21',worktree=str(P.cwd()),extraction='pdftotext -enc UTF-8 (MiKTeX xpdf build, as in earlier rounds); split by form feed',baseline=str(prev),model='claude sonnet (Agent subagent)',effort='default',submitted_source='deliverables/trim-draft-2026-12-21/manuscript',adjustments='Same profiles, rubric and briefs as the 21 Dec Sonnet round. Only the paper path, page count and line count changed. Read tool only. The baseline round reviewed PDF 168F093A, which predates both the random-key baseline and the trimmed draft.')
for name,p in [('submitted',d/'submitted.pdf'),('rebuilt',d/'build/main.pdf'),('clean',d/'clean.pdf')]:
 pages=cmd('pdftotext','-enc','UTF-8',str(p),'-').split('\f')
 if not pages[-1].strip():pages.pop()
 assert len(pages)==40 and all(x.strip() for x in pages) and 'Limitations' in pages[8],(name,len(pages))
 M[name]=dict(sha256=sha(p),pages=len(pages))
 M.setdefault('text',{})[name]=hashlib.sha256('\f'.join(pages).encode()).hexdigest()
M['rebuild_text_match']=M['text']['rebuilt']==M['text']['submitted']
paper='\n\n'.join(f'===== PDF page {i} of 40 =====\n\n{x.strip()}' for i,x in enumerate(pages,1))+'\n'
(d/'paper.txt').write_text(paper,encoding='utf8',newline='\n')
M['lines']=len(paper.splitlines())
for i in range(1,4):
 f=f'brief-r{i}.txt'
 t=(prev/f).read_text(encoding='utf8')
 for old,new in [(prev.name,d.name),('5403 lines',f"{M['lines']} lines"),('(38 pages)','(40 pages)'),('of 38 =====','of 40 =====')]:
  assert old in t,(f,old); t=t.replace(old,new)
 assert not re.search(r'\b38\b',t)
 (d/f).write_text(t,encoding='utf8')
M['files']={p.name:sha(p) for p in sorted(d.glob('*.txt'))}
(d/'manifest.json').write_text(json.dumps(M,indent=2))
print(M['lines'],M['rebuild_text_match'],M['submitted']['sha256'][:8],M['clean']['sha256'][:8])
