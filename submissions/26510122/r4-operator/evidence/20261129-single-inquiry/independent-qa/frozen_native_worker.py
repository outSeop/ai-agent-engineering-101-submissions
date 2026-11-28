"""Test-only exact-source kernel, NOT ordinary SDK or unchanged-clock proof."""
import hashlib,json,os,runpy,socket,stat,sys,time
from pathlib import Path

def main():
 root,tool,digest,clock=Path(sys.argv[1]),sys.argv[2],sys.argv[3],float(sys.argv[4])
 assert root.resolve(strict=True)==root and stat.S_IMODE(root.stat().st_mode)==0o700
 assert tool.replace('_','').isalnum()
 p=root/'tools'/tool/'logic.py';blob=p.read_bytes();assert hashlib.sha256(blob).hexdigest()==digest
 args=json.loads(sys.stdin.buffer.read(65537));assert isinstance(args,dict)
 os.chdir(root)
 def deny(*a,**k):raise PermissionError('network_disabled_in_kernel_fixture')
 socket.socket=deny;socket.create_connection=deny
 # Only this disposable kernel process receives a fixed WALL clock.
 # Real monotonic scheduling, parent provider and SDK source are unchanged.
 time.time=lambda:clock
 namespace=runpy.run_path(str(p),run_name='_independent_exact_native_kernel')
 class NoWalletKernelContext:
  def __getattr__(self,name):raise PermissionError('kernel_context_has_no_'+name)
 result=namespace['run'](args,NoWalletKernelContext())
 sys.stdout.write(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))
if __name__=='__main__':main()
