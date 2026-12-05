#!/usr/bin/env python3
"""Fail-closed admission-only CI route; every other change uses full validation."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
import qtr_c90_admission_liveness as admission
ROOT=Path(__file__).resolve().parents[1]
INDEX=admission.INDEX
PREFIX=admission.DIR+'/'
RECEIPT=re.compile(re.escape(PREFIX)+r'QTR-C90-CONTINUOUS-(?:min_plus_hamming|soft_tropical_base_2|sum_product_bsc_p_0_1)-CLASS[0-9]{3}-ADMISSION\.json')
SHA=re.compile(r'[0-9a-f]{40}')
SENTINEL_INTERVAL=8

def require(ok,msg):
    if not ok:raise ValueError(msg)

def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args])

def strict_json(raw):
    def pairs(items):
        result={}
        for k,v in items:
            require(k not in result,'duplicate JSON key')
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=pairs)

def route_paths(changes):
    index=[c for c in changes if c[0]==INDEX]
    if len(index)!=1 or index[0][1:]!=('M','100644','100644'):return False
    return len(changes)>1 and all(path==INDEX or (RECEIPT.fullmatch(path) and (status,old,new)==('A','000000','100644')) for path,status,old,new in changes)

def validate_delta(old,new,paths,load,base):
    require(set(old)==set(new)=={'record_type','entries'} and old['record_type']==new['record_type']=='QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1','index schema')
    before,after=old['entries'],new['entries']
    require(isinstance(before,list) and isinstance(after,list) and after[:len(before)]==before,'historical index prefix changed')
    added=after[len(before):]
    require(1<=len(added)<=8,'bounded append count')
    require({PREFIX+r['file'] for r in added}==set(paths) and len(paths)==len(added),'receipt roster mismatch')
    for row in added:
        require(set(row)=={'algebra','logical_class','file','sha256'},'receipt index row shape')
        raw=load(PREFIX+row['file']);require(hashlib.sha256(raw).hexdigest()==row['sha256'],'receipt digest mismatch')
        e=strict_json(raw);admission.validate_new_reviews(e)
        require(all(r['subject']['base_commit']==base for r in e['logical_review_passes']),'review base mismatch')
    return 'full' if len(before)//SENTINEL_INTERVAL!=len(after)//SENTINEL_INTERVAL else 'admission'

def decide(base,head):
    require(SHA.fullmatch(head) and git('rev-parse','HEAD').decode().strip()==head,'exact head mismatch')
    if not SHA.fullmatch(base or '') or base=='0'*40:return 'full'
    if subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',base,head],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode!=0:return 'full'
    raw=git('diff','--raw','-z','--no-renames',base,head).split(b'\0');require(raw[-1]==b'' and len(raw)%2==1,'raw diff format')
    changes=[]
    for meta,path in zip(raw[0:-1:2],raw[1:-1:2]):
        old,new,_,_,status=meta.decode().lstrip(':').split();changes.append((path.decode(),status,old,new))
    if not route_paths(changes):return 'full'
    load=lambda path:git('show',head+':'+path)
    result=validate_delta(strict_json(git('show',base+':'+INDEX)),strict_json(load(INDEX)),[p for p,_,_,_ in changes if p!=INDEX],load,base)
    admission.validate_protected_index(ROOT)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([sys.executable,str(ROOT/'scripts/qtr_c90_selector_batches.py'),'campaign-plan',str(Path(td)/'pending.json'),'--protected-head',head],check=True,stdout=sys.stderr)
    return result

def main():
    if not __debug__:raise SystemExit('optimized Python prohibited')
    event=strict_json(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes())
    kind=os.environ['GITHUB_EVENT_NAME'];head=os.environ['SUBJECT_SHA']
    base=event.get('pull_request',{}).get('base',{}).get('sha') if kind=='pull_request' else event.get('before') if kind=='push' else None
    route=decide(base,head)
    print('route='+route)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('route='+route+'\n')
if __name__=='__main__':main()
