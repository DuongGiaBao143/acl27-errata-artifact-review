import sys,subprocess,json,hashlib,pathlib
P=pathlib.Path
d,prev=map(P,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a):return subprocess.check_output(a).decode('utf8')
M=dict(branch=cmd('git','branch','--show-current').strip(),head=cmd('git','rev-parse','HEAD').strip(),dirty=(d/'initial-status.txt').read_text().splitlines(),date='2026-12-21',worktree=str(P.cwd()),extraction='pdftotext -enc UTF-8 (MiKTeX xpdf build, as in earlier rounds); split by form feed',baseline=str(prev),model='claude sonnet (Agent subagent)',effort='default',adjustments='Same profiles, rubric and briefs as the 20 Dec round. Updated line count only. Read-only text only. Run as Claude Code Agent subagents with model sonnet, Read tool only. Temperature unspecified.')
for name,p in [('submitted',d/'submitted.pdf'),('rebuilt',d/'build/main.pdf'),('clean',d/'clean.pdf')]:
 pages=cmd('pdftotext','-enc','UTF-8',str(p),'-').split('\f')
 if not pages[-1].strip():pages.pop()
 found=[(i,s) for s in ['Discussion and Conclusion','Limitations','References'] for i,page in enumerate(pages,1) if s in page][:7]
 print(name,sha(p)[:8],len(pages),found)
 assert len(pages)==38 and all(x.strip() for x in pages) and 'Limitations' in pages[8]
 M[name]=dict(sha256=sha(p),pages=len(pages))
M['rebuild_match']=M['rebuilt']==M['submitted']
paper='\n\n'.join(f'===== PDF page {i} of 38 =====\n\n{x.strip()}' for i,x in enumerate(pages,1))+'\n'
(d/'paper.txt').write_text(paper,encoding='utf8',newline='\n')
M['lines']=len(paper.splitlines())
print(M['lines'])
for i in range(1,4):
 f=f'brief-r{i}.txt'
 t=(prev/f).read_text(encoding='utf8'); assert '5396 lines' in t
 (d/f).write_text(t.replace('5396 lines',str(M['lines'])+' lines'),encoding='utf8')
M['files']={p.name:sha(p) for p in sorted(d.glob('*.txt'))}
(d/'manifest.json').write_text(json.dumps(M,indent=2))
