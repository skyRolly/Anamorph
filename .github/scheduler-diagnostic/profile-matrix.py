import concurrent.futures, datetime, hashlib, importlib.util, json, pathlib, sys, tempfile, threading, time, traceback
out=pathlib.Path(sys.argv[1]);driver=pathlib.Path(sys.argv[2]).resolve();checker=pathlib.Path(sys.argv[3]).resolve()
out.mkdir(exist_ok=False)
sys.argv=[str(driver),str(checker)]
spec=importlib.util.spec_from_file_location('integrity_profile',driver);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z');lock=threading.Lock();events=[]
def record(kind,**detail):
 with lock:events.append({'kind':kind,'elapsed':time.monotonic()-start,**detail})
old_command=mod.command
def command(args,cwd,**kwargs):
 is_clone=len(args)>2 and args[0]=='git' and args[1]=='clone'
 if is_clone:record('clone_start',target=str(args[-1]))
 try:return old_command(args,cwd,**kwargs)
 finally:
  if is_clone:record('clone_end',target=str(args[-1]))
mod.command=command
local=threading.local()
old_cli=mod.cli
def timed_cli(repo, mode, base, **kwargs):
 record('cli_start',case=local.case,variant=local.variant,mode=mode)
 try:
  result=old_cli(repo,mode,base,**kwargs);record('cli_end',case=local.case,variant=local.variant,mode=mode,exit=result.returncode);return result
 except BaseException as error:
  record('cli_failure',case=local.case,variant=local.variant,mode=mode,error=repr(error));raise
mod.cli=timed_cli
OriginalExecutor=concurrent.futures.ThreadPoolExecutor
class MeasuredExecutor(OriginalExecutor):
 def submit(self,fn,*args,**kwargs):
  case,variant=args[0],args[1];label=case[0];record('submit',case=label,variant=variant)
  def invoke():
   local.case=label;local.variant=variant;record('start',case=label,variant=variant)
   try:
    result=fn(*args,**kwargs);record('success',case=label,variant=variant);return result
   except BaseException as error:
    record('failure',case=label,variant=variant,error=repr(error));raise
   finally:record('end',case=label,variant=variant)
  return super().submit(invoke)
mod.concurrent.futures.ThreadPoolExecutor=MeasuredExecutor
failed=None
try:
 with tempfile.TemporaryDirectory(prefix='matrix-',dir=out) as tmp:mod.reviewed_base_diagnostic_controls(pathlib.Path(tmp))
except BaseException:
 failed=traceback.format_exc()
with (out/'events.json').open('x',encoding='ascii') as f:json.dump(events,f,indent=2)
starts=[e for e in events if e['kind']=='start'];ends=[e for e in events if e['kind']=='end'];clones=[e for e in events if e['kind'].startswith('clone_')]
res={'utc_start':utc,'utc_end':datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z'),'driver':str(driver),'driver_sha256':hashlib.sha256(driver.read_bytes()).hexdigest(),'checker_sha256':hashlib.sha256(checker.read_bytes()).hexdigest(),'elapsed_seconds':time.monotonic()-start,'starts':len(starts),'ends':len(ends),'assertions':mod.CASES,'clones':clones,'failure':failed,'events_sha256':hashlib.sha256((out/'events.json').read_bytes()).hexdigest()}
with (out/'receipt.json').open('x',encoding='ascii') as f:json.dump(res,f,indent=2)
print(json.dumps(res,indent=2));sys.exit(1 if failed else 0)
