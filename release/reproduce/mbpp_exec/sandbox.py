"""Run untrusted programs in a fixed pool of offline, unprivileged Docker containers.

No host directory is mounted. The driver below is the only trusted code sent to a container.
Programs arrive as data over stdin and each one runs in a fresh child process.
"""
import concurrent.futures as cf
import hashlib
import json
import queue
import selectors
import subprocess

LIMITS = ("--network=none", "--read-only", "--user=65534:65534", "--cap-drop=ALL",
          "--security-opt=no-new-privileges", "--pids-limit=32", "--memory=512m",
          "--memory-swap=512m", "--cpus=1", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=32m",
          "--workdir=/tmp", "-e", "OMP_NUM_THREADS=1", "-e", "OPENBLAS_NUM_THREADS=1",
          "-e", "PYTHONHASHSEED=0", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONWARNINGS=ignore")

DRIVER = r"""
import hashlib, importlib.metadata, json, os, re, resource, subprocess, sys, tempfile
sys.path.insert(0, '/opt/hf')
from execute import check_correctness
assert os.getuid() == 65534 and sys.version_info[:3] == (3, 11, 18)
assert os.statvfs('/').f_flag & os.ST_RDONLY
assert os.listdir('/sys/class/net') == ['lo']
assert hashlib.sha256(open('/opt/hf/execute.py', 'rb').read()).hexdigest() == sys.argv[1]
assert importlib.metadata.version('numpy') == '1.26.4'
resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
print('ready', flush=True)
for line in sys.stdin:
    kind, program, limit, task, completion = json.loads(line)
    if kind == 'lm':
        # code_eval imports NumPy before forking. Importing inside the guard can fail.
        if 'numpy' not in sys.modules:
            import numpy as np
            assert np.__version__ == '1.26.4'
        r = check_correctness(program, limit, task, completion)
        if r['result'].startswith('failed:'):
            r['result'] = 'missing_dependency' if 'No module named' in r['result'] else 'failed'
    else:
        assert kind == 'scope'
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as errors:
            try:
                p = subprocess.run([sys.executable, '-B', '-s', '-'], input=program.encode(), cwd=folder,
                                   stdout=subprocess.DEVNULL, stderr=errors, timeout=limit)
                errors.seek(0)
                lines = errors.read(1048576).decode(errors='replace').splitlines()
                last = lines[-1].split(':', 1)[0] if lines else ''
                error = last if re.fullmatch('[a-zA-Z]{1,45}Error', last) else 'other'
                r = dict(status='success' if p.returncode == 0 else 'failed',
                         result='passed' if p.returncode == 0 else error)
            except subprocess.TimeoutExpired:
                r = dict(status='timeout', result='timed out')
    r['digest'] = hashlib.sha256(program.encode()).hexdigest()
    print(json.dumps(r), flush=True)
"""


class Worker:
    def __init__(self, docker, image, execute_sha256):
        command = [docker, "run", "--rm", "-i", "--pull=never", *LIMITS, image,
                   "python", "-B", "-u", "-c", DRIVER, execute_sha256]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        if self.read(90) != b"ready":
            raise RuntimeError("The sandbox did not pass its own checks")

    def read(self, timeout):
        # A transport failure stops the run. It never becomes a verdict.
        if not self.selector.select(timeout):
            raise RuntimeError("No sandbox reply")
        line = self.process.stdout.readline(4096).strip()
        if not line:
            raise RuntimeError("A sandbox worker stopped")
        return line

    def run(self, kind, program, timeout, task=0, completion=0):
        self.process.stdin.write((json.dumps([kind, program, timeout, task, completion]) + "\n").encode())
        self.process.stdin.flush()
        reply = json.loads(self.read(timeout + 15))
        if reply["digest"] != hashlib.sha256(program.encode()).hexdigest():
            raise RuntimeError("The sandbox ran a different program")
        return reply

    def close(self):
        self.process.stdin.close()
        self.selector.close()
        self.process.wait(timeout=25)


class Pool:
    """Hand each request to an idle container."""

    def __init__(self, size, docker, image, execute_sha256):
        self.size, self.idle = size, queue.Queue()
        self.arguments = docker, image, execute_sha256

    def __enter__(self):
        with cf.ThreadPoolExecutor(self.size) as threads:
            for worker in threads.map(lambda _: Worker(*self.arguments), range(self.size)):
                self.idle.put(worker)
        return self

    def run(self, *request):
        worker = self.idle.get()
        try:
            return worker.run(*request)
        finally:
            self.idle.put(worker)

    def __exit__(self, *_):
        for _ in range(self.size):
            self.idle.get().close()
