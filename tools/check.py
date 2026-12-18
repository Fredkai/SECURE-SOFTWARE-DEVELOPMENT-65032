"""Run in the project root using an environment with the pinned scanning tools."""
from pathlib import Path
from subprocess import run
import sys,json,shutil

out=Path('evidence')
out.mkdir(exist_ok=True)
def run_check(program,args,report,valid=(0,)):
    exe=shutil.which(program)
    if not exe:
        raise SystemExit("Install "+program)
    result=run([exe,*args],text=True,capture_output=True,timeout=180)
    if result.returncode not in valid:
        print(result.stderr)
        raise SystemExit(program+" could not complete")
    obj=json.loads(result.stdout)
    (out/report).write_text(json.dumps(obj,indent=2)+"\n",encoding="utf8")
    return obj

scan=run_check('bandit',['-f','json','portal.py','web.py'],'static.json',(0,1))
secrets=run_check('detect-secrets',['scan','--all-files','portal.py','web.py','test_web.py','test_portal.py','test_security.py','tools','requirements.txt','.github'],'secrets.json')
deps=run_check('pip-audit',['--disable-pip','--no-deps','-r','requirements.txt','-f','json'],'dependencies.json',(0,1))
print('Bandit findings',len(scan['results']),'Secret flags',len(secrets['results']),'Python distributions',len(deps['dependencies']))
if scan['errors'] or secrets['results'] or any(i["issue_severity"] in ("HIGH","MEDIUM") for i in scan['results']) or any(d.get('vulns') or d.get('skip_reason') for d in deps['dependencies']):
    raise SystemExit("Review findings before packaging")

