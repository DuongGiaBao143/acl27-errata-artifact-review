from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
source_only="--source-only" in sys.argv
n=0
for line in (root/"SHA256SUMS.txt").read_text().splitlines():
    expected,name=line.split("  ",1)
    p=root/name
    if source_only and (name.startswith("artifact/data/") or name.startswith("artifact/results/")):
        continue
    if not p.is_file() or p.is_symlink():raise SystemExit("Missing regular file: "+name)
    with p.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
    if actual!=expected:raise SystemExit("Hash mismatch: "+name)
    n+=1
for name,target in json.loads((root/"SYMLINKS.json").read_text()).items():
    p=root/name
    if not p.is_symlink() or str(p.readlink())!=target or not p.resolve().is_relative_to(root):
        raise SystemExit("Missing/unsafe relative symlink: "+name)
print("Verified",n,"files and all internal symlinks", "(source subset only)" if source_only else "(complete snapshot)")
