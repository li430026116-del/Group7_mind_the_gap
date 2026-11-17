import sys, os, time, logging, traceback, asyncio
from pathlib import Path
from jupyter_client import KernelManager
root=Path.cwd(); out=root/'outputs/kernel_diagnostic'
logging.basicConfig(filename=str(out/'client.log'),level=logging.DEBUG,format='%(asctime)s %(name)s %(levelname)s %(message)s',force=True)
for name in ['ipykernel','jupyter_client','zmq']: logging.getLogger(name).setLevel(logging.DEBUG)
print('INTERPRETER',sys.executable,sys.version,flush=True)
print('NOTE: pyzmq native assertions are captured on stderr; Python DEBUG logging cannot enable native libzmq tracing.',flush=True)
km=KernelManager(kernel_name='stat4073-dm',log=logging.getLogger('jupyter_client.lifecycle'))
kc=None; proc=None; stage='startup'; clean=False
with open(out/'kernel.stdout.log','w',encoding='utf-8') as so, open(out/'kernel.stderr.log','w',encoding='utf-8') as se:
 try:
  print('START startup',flush=True)
  km.start_kernel(stdout=so,stderr=se,extra_arguments=['--debug','--HistoryManager.hist_file=:memory:'])
  proc=km.provisioner.process
  print('PASS startup PID',proc.pid,flush=True)
  stage='connection'; kc=km.blocking_client();kc.start_channels()
  print('PASS connection channels started',flush=True)
  stage='readiness';kc.wait_for_ready(timeout=25)
  print('PASS readiness (connection handshake confirmed)',flush=True)
  stage='execution';mid=kc.execute("import sys\nprint('LIFECYCLE_RESULT', 2 + 2)\nprint('KERNEL_INTERPRETER', sys.executable)")
  deadline=time.monotonic()+25;idle=False; result=False
  while time.monotonic()<deadline:
   msg=kc.get_iopub_msg(timeout=max(0.1,deadline-time.monotonic()))
   if msg.get('parent_header',{}).get('msg_id')!=mid: continue
   typ=msg['header']['msg_type'];content=msg['content']
   print('IOPUB',typ,repr(content),flush=True)
   if typ=='error': raise RuntimeError(str(content))
   if typ=='stream' and 'LIFECYCLE_RESULT 4' in content.get('text',''):result=True
   if typ=='status' and content['execution_state']=='idle':idle=True;break
  deadline=time.monotonic()+10
  while True:
   reply=kc.get_shell_msg(timeout=max(0.1,deadline-time.monotonic()))
   if reply.get('parent_header',{}).get('msg_id')==mid: break
  print('SHELL_REPLY',repr(reply['content']),flush=True)
  assert reply['parent_header']['msg_id']==mid and reply['content']['status']=='ok' and idle and result
  print('PASS execution and result receipt',flush=True)
  stage='graceful shutdown'
  km.shutdown_kernel(now=False,restart=False)
  code=proc.wait(timeout=15)
  print('KERNEL_EXIT_CODE',code,flush=True)
  clean=code==0
  print('PASS graceful shutdown' if clean else 'FAIL graceful shutdown',flush=True)
 except Exception:
  print('FAIL STAGE',stage,flush=True);traceback.print_exc()
 finally:
  if proc is not None and proc.poll() is None:
   print('CLEANUP terminating remaining diagnostic kernel',flush=True)
   try: km.shutdown_kernel(now=True)
   except Exception: traceback.print_exc();proc.kill()
   try: proc.wait(timeout=10)
   except Exception: traceback.print_exc()
  if kc is not None:
   kc.stop_channels()
  try: km.cleanup_resources()
  except Exception: traceback.print_exc()
  print('FINAL_KERNEL_EXIT_CODE',None if proc is None else proc.poll(),flush=True)
print('DIAGNOSTIC_COMPLETE clean=',clean,flush=True)
sys.exit(0 if clean else 1)

