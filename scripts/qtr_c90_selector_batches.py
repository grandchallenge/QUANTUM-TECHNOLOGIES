#!/usr/bin/env python3
"""Transport-only ordered C90 selector batching; frozen scientific source unchanged.

Full frozen 347-selector class validation remains external and mandatory.
"""
import argparse, hashlib, json, pathlib, os

# The source-locked custody predicates use asserts: optimized Python cannot bypass them.
if not __debug__:
    raise SystemExit("C90_BATCH_CUSTODY_FAIL_CLOSED_PYTHON_OPTIMIZATION")
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):
    o=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):o.update(b)
    return o.hexdigest()
def lines(p):
    b=p.read_bytes()
    assert b.endswith(b'\n') and b'\r' not in b and b'\x00' not in b
    return b.splitlines(keepends=True)
def commit(p,b):
    assert not p.exists(), "refuse overwrite"
    tmp=p.with_name(p.name+'.partial')
    with tmp.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
HEAD="675865123437c3d6c908c7a3af337fd4023c5d0b"
ACTIVATION="0c1f5591a097adc285dec4cbfc320eeebd2c65d3"
GRAPHS={
"sum_product_bsc_p_0_1":("0","2efe52e17c6d66920b23738987818184657caf479c60c78712dff6db4a306bde"),
"soft_tropical_base_2":("1","9647b3e7fb2ee7f6f87d7e3fe6ce6779bd756e100f86f3dc13e7dc5385b5df9a"),
"min_plus_hamming":("2","dd58a7e0c59626032d8714827d9f1097a33a78fd426c7d972407b32340890bb0"),
}
def plan(inp,out,batch,logical_class,algebra):
    assert batch==16 and 0<=logical_class<256 and algebra in GRAPHS
    src=lines(inp);assert len(src)==347
    parsed=[]
    for i,row in enumerate(src):
        bits=row.decode('ascii').strip().split()
        assert len(bits)==2
        idx,coord=map(int,bits)
        assert idx==i*256+logical_class
        assert 0<=coord<(1<<49)
        parsed.append((idx,coord))
    assert len(set(idx for idx,_ in parsed))==347
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    manifest={'schema':'C90_BATCH_TRANSPORT/1','input_sha256':sha(b''.join(src)),'selector_count':347,'logical_class':logical_class,'batch_size':batch,'entries':[],'algebra':algebra,'source_head':HEAD,'activation_head':ACTIVATION,'native_graph_sha256':GRAPHS[algebra][1],'quality_exposed':False}
    for number,start in enumerate(range(0,347,batch)):
        rows=src[start:start+batch]
        filename=f'batch-{number:03d}.selectors.txt'
        commit(out/filename,b''.join(rows))
        manifest['entries'].append({'number':number,'start':start,'count':len(rows),'selector_sha256':sha(b''.join(rows)),'selector_file':filename,'first_selector_index':parsed[start][0],'last_selector_index':parsed[start+len(rows)-1][0]})
    commit(out/'manifest.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
    print('BATCH_PLAN_OK',len(manifest['entries']),'SELECTORS',len(src))
def join(folder,output):
    m=json.loads((folder/'manifest.json').read_text())
    assert m['schema']=='C90_BATCH_TRANSPORT/1' and m['selector_count']==347
    assert isinstance(m.get('logical_class'),int) and 0<=m['logical_class']<256
    assert m.get('algebra') in GRAPHS and m.get('source_head')==HEAD and m.get('activation_head')==ACTIVATION
    assert m.get('native_graph_sha256')==GRAPHS[m['algebra']][1] and m.get('quality_exposed') is False
    assert m.get('batch_size')==16 and len(m['entries'])==22
    allsel=b'';allrows=b'';seen=set();pos=0;engine_sha=None
    for index,e in enumerate(m['entries']):
        assert e['number']==index and e['start']==pos and e['count']==min(m['batch_size'],347-pos)
        sel=lines(folder/e['selector_file'])
        assert len(sel)==e['count'] and sha(b''.join(sel))==e['selector_sha256']
        for j,r in enumerate(sel):
            assert int(r.split()[0])==(pos+j)*256+m['logical_class']
        allsel+=b''.join(sel)
        result=folder/f'batch-{index:03d}.rows.jsonl'
        rr=lines(result)
        assert len(rr)==e['count'],(result,len(rr),e['count'])
        for s,r in zip(sel,rr):
            idx,coordinate=map(int,s.decode('ascii').split())
            obj=json.loads(r)
            assert obj['selector_index']==idx and obj['selector_coordinate']==coordinate
            assert obj['algebra_id']==int(GRAPHS[m['algebra']][0])
            assert obj['quality_exposed'] is False and obj['status']=='C90_COMPACT_NATIVE_SELECTOR_EVALUATED'
            assert idx not in seen
            seen.add(idx)
        receipt=folder/f'batch-{index:03d}.verified.json'
        assert receipt.is_file() and not receipt.is_symlink(),receipt
        claim=json.loads(receipt.read_text())
        assert claim['record_type']=='QTR_C90_FROZEN_NATIVE_BATCH_CUSTODY/1'
        assert claim['source_head']==HEAD and claim['activation_head']==ACTIVATION
        assert claim['logical_class']==m['logical_class'] and claim['algebra']==m['algebra']
        assert claim['native_graph_sha256']==m['native_graph_sha256']
        assert claim['batch']==index and claim['count']==e['count'] and claim['start']==pos
        assert claim['selectors_sha256']==e['selector_sha256'] and claim['rows_sha256']==sha(b''.join(rr))
        assert claim['quality_exposed'] is False and claim['status']=='NATIVE_BATCH_VERIFIED__NO_SCIENTIFIC_PROMOTION'
        assert isinstance(claim['evaluator_sha256'],str) and len(claim['evaluator_sha256'])==64
        if claim['evaluator_sha256']=='e9c63b0d329e165cf96a1de37ee324f52ed35a95201dae347c4c6a4a3f35384c':
            import qtr_c90_compact_batch as compact
            binding=compact.custody_fields(folder,index,claim['compact_binding_sha256'],claim['compact_runtime_sha256'])
            assert binding['algebra']==m['algebra'] and binding['logical_class']==m['logical_class']
        else:
            assert 'compact_binding_sha256' not in claim and 'compact_runtime_sha256' not in claim
        if engine_sha is None:engine_sha=claim['evaluator_sha256']
        assert engine_sha==claim['evaluator_sha256']
        allrows+=b''.join(rr)
        pos+=e['count']
    assert pos==len(seen)==347 and sha(allsel)==m['input_sha256']
    commit(output,allrows)
    print('BATCH_REASSEMBLY_OK',pos,'ROWS_SHA256',sha(allrows))
def verify(folder,batch,evaluator,graph,*,compact_binding_sha=None,compact_runtime_sha=None):
    m=json.loads((folder/'manifest.json').read_text())
    assert m['schema']=='C90_BATCH_TRANSPORT/1' and m['source_head']==HEAD and m['activation_head']==ACTIVATION
    assert m['selector_count']==347 and m['batch_size']==16 and len(m['entries'])==22
    assert m['algebra'] in GRAPHS and m['native_graph_sha256']==GRAPHS[m['algebra']][1]
    assert 0<=batch<len(m['entries']) and m['quality_exposed'] is False
    assert m['logical_class'] in range(256) and m['entries'][batch]['start']==16*batch
    assert not evaluator.is_symlink() and evaluator.is_file()
    assert not graph.is_symlink() and graph.is_file()
    assert h(graph)==GRAPHS[m['algebra']][1], 'ORIGINAL_COMPILED_GRAPH_IDENTITY_DRIFT'
    e=m['entries'][batch]
    selector=folder/e['selector_file'];output=folder/f"batch-{batch:03d}.rows.jsonl"
    selector_lines=selector.read_bytes().splitlines();rr=output.read_bytes().splitlines()
    assert len(selector_lines)==len(rr)==e['count'] and h(selector)==e['selector_sha256']
    for j,(s,r) in enumerate(zip(selector_lines,rr)):
        i,c=map(int,s.split()); obj=json.loads(r)
        assert i==(e['start']+j)*256+m['logical_class']
        assert obj['selector_index']==i and obj['selector_coordinate']==c
        assert obj['algebra_id']==int(GRAPHS[m['algebra']][0])
        assert obj['status']=='C90_COMPACT_NATIVE_SELECTOR_EVALUATED' and obj['quality_exposed'] is False
    engine=h(evaluator)
    compact_engine='e9c63b0d329e165cf96a1de37ee324f52ed35a95201dae347c4c6a4a3f35384c'
    compact_fields={}
    if engine==compact_engine:
        import qtr_c90_compact_batch as compact
        assert compact_binding_sha is not None and compact_runtime_sha is not None, 'COMPACT_ROUTE_REQUIRES_GUARDED_CUSTODY'
        binding=compact.custody_fields(folder,batch,compact_binding_sha,compact_runtime_sha)
        assert binding['algebra']==m['algebra'] and binding['logical_class']==m['logical_class']
        compact_fields={'compact_binding_sha256':compact_binding_sha,'compact_runtime_sha256':compact_runtime_sha}
    else:
        assert compact_binding_sha is None and compact_runtime_sha is None, 'COMPACT_BINARY_IDENTITY_DRIFT'
    evidence={'record_type':'QTR_C90_FROZEN_NATIVE_BATCH_CUSTODY/1',
        'source_head':HEAD,'activation_head':ACTIVATION,'algebra':m['algebra'],
        'logical_class':m['logical_class'],'batch':batch,'start':e['start'],'count':e['count'],
        'native_graph_sha256':m['native_graph_sha256'],'evaluator_sha256':engine,
        'selectors_sha256':e['selector_sha256'],'rows_sha256':h(output),
        'quality_exposed':False,'status':'NATIVE_BATCH_VERIFIED__NO_SCIENTIFIC_PROMOTION',**compact_fields}
    dest=folder/f"batch-{batch:03d}.verified.json"
    assert not dest.exists(), 'RECEIPT_EXISTS_RECONCILE_BEFORE_RETRY'
    tmp=dest.with_suffix('.partial')
    with tmp.open('xb') as f:
        f.write((json.dumps(evidence,sort_keys=True,indent=2)+'\n').encode());f.flush();os.fsync(f.fileno())
    os.replace(tmp,dest)
    print('C90_NATIVE_BATCH_CUSTODY_VERIFIED',batch,e['count'],evidence['rows_sha256'])


# Derived operating index only. GitHub admission evidence remains authoritative.
ADMISSION_FILE = pathlib.Path(__file__).resolve().parents[1] / "evidence/QTR-C90-SOFT-CLASS0-ADMISSION-001.json"
ADMISSION_FILE_SHA256 = "59140a9dd0f54bd83f1508c017cce75ea64bd330fe3ed2289b6f86ea5cecef04"
PREVIOUS_ADMITTED = {
    ("sum_product_bsc_p_0_1", 0): "170d2bd56ed19120ad4a58e9ae27cbcf671c2c1abdf013412c4a78c87737631c",
    ("min_plus_hamming", 0): "d186b8392bbfb6aedf03ddb9cc1474486c7b4a4090da739a7e6f6e2c3b0250cc",
}
CONTINUOUS_INDEX = ADMISSION_FILE.parent / "QTR-C90-CONTINUOUS-ADMISSIONS-001.json"
# Fixed disjoint substrate partition. Previously admitted classes retain
# their original provenance; every later soft/min class is Colab-only.
COLAB_LANES = {
    ("soft_tropical_base_2",2): "gcl-qtr-soft-002-20261201",
    ("min_plus_hamming",2): "gcl-qtr-min-002-20261201",
    **{(a,k): f"gcl-qtr-{label}-{k:03d}-rolling"
       for a,label in (("soft_tropical_base_2","soft"),("min_plus_hamming","min"))
       for k in range(3,256)},
}
CHAD_RECOVERY_PATH=pathlib.Path(__file__).resolve().parents[1]/"execution/external/QTR-C90-EXACT-DECODER-001/CHAD-RECOVERY-20261210.json"
CHAD_RECOVERY_SHA="8e4dc487797c20e7925bd51bc24fcbb0502b35aa9637a4e57aa0f849ce8f209a"
def recovery_roster():
    assert h(CHAD_RECOVERY_PATH)==CHAD_RECOVERY_SHA,"CHAD recovery authority drift"
    r=json.loads(CHAD_RECOVERY_PATH.read_text())
    assert r["record_type"]=="QTR_C90_CHAD_RECOVERY/1" and r["provider_attempt_reset"] is False and r["quality_exposed"] is False
    return r["classes"]
CHAD_RECOVERY=recovery_roster()
def recovery_entry(a,k):
    return CHAD_RECOVERY.get(f"{a}/class-{k:03d}")
FALLBACK_PATH=CHAD_RECOVERY_PATH.with_name("CHAD-UNSTARTED-20261221.json")
FALLBACK_SHA="08aa95b1baedc3aacd5a32152de32a1d60747cecc5e8310c1aa3e7ceb9e224bc"
def fallback_roster():
    assert h(FALLBACK_PATH)==FALLBACK_SHA,"fallback authority drift"
    r=json.loads(FALLBACK_PATH.read_text())
    assert r["record_type"]=="QTR_C90_CHAD_UNSTARTED_FALLBACK/1" and r["provider_attempt_reset"] is False and r["quality_exposed"] is False
    return frozenset(r["classes"]),r.get("historical",{})
CHAD_FALLBACK,CHAD_FALLBACK_HISTORY=fallback_roster()
def fallback_entry(a,k):
    return f"{a}/class-{k:03d}" in CHAD_FALLBACK
def historical_fallback(a,k):
    return CHAD_FALLBACK_HISTORY.get(f"{a}/class-{k:03d}")
def fallback_custody(folder,a,k):
    row=historical_fallback(a,k)
    def check(ok,msg):
        if not ok:raise ValueError(msg)
    check(not list(folder.glob("batch-*.verified.json")),"unexpected provider receipt in fallback")
    files={str(x.relative_to(folder)):h(x) for d in folder.glob("provider-attempt-*") for x in d.rglob("*") if x.is_file() and not x.is_symlink()}
    check(files==(row["files"] if row else {}),"fallback provider history changed")
    if row:
        blocked=folder/"blocked.json"
        check((h(blocked) if blocked.is_file() else None)==row["blocked_sha256"],"fallback quarantine drift")
def local_eligible(a,k):
    return (a,k) not in COLAB_LANES or recovery_entry(a,k) is not None or fallback_entry(a,k)
def class_provenance(a,k,batch=None):
    # Class-level default remains the historical provider partition; use
    # explicit batch identity for transferred classes and protected receipts.
    if fallback_entry(a,k):return "CHAD_LOCAL_OS_ONLY"
    row=recovery_entry(a,k)
    if row is not None and batch is not None:
        assert type(batch) is int and 0<=batch<22
        return "COLAB_PROVIDER_CUSTODY" if str(batch) in row["retained_receipts"] else "CHAD_LOCAL_OS_ONLY"
    return "COLAB_PROVIDER_CUSTODY" if (a,k) in COLAB_LANES else "CHAD_LOCAL_OS_ONLY"
def recovery_custody(folder,a,k):
    def check(ok,msg):
        if not ok:raise ValueError(msg)
    row=recovery_entry(a,k)
    if row is None:return
    original=folder/"blocked.json";archived=folder/"blocked-chad-recovery-20261210.json"
    check(original.is_file()!=archived.is_file(),"missing or duplicate original quarantine")
    check(h(original if original.is_file() else archived)==row["quarantine_sha256"],"quarantine identity")
    check({p.name for p in folder.glob("provider-attempt-*")}=={"provider-attempt-1","provider-attempt-2"},"provider attempt history changed")
    for n,files in row["attempts"].items():
        for name,sha in files.items():
            p=folder/f"provider-attempt-{n}"/name
            check(p.is_file() and not p.is_symlink() and h(p)==sha,"provider history drift")
    found={str(int(p.name[6:9])):h(p) for p in folder.glob("batch-*.verified.json")}
    check(found==row["retained_receipts"],"retained provider receipt drift")
    check(sorted(set(range(22))-set(map(int,found)))==row["missing_batches"],"recovery roster incomplete")

def continuous_admissions(index, done):
    """Read only protected, explicitly admitted, hash-bound class receipts."""
    import re
    obj=json.loads(index.read_text())
    assert obj["record_type"]=="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1"
    assert set(obj)=={"record_type","entries"}
    result=dict(done)
    for row in obj["entries"]:
        a,k=row["algebra"],row["logical_class"]
        assert a in GRAPHS and type(k) is int and 0<=k<256 and (a,k) not in result
        name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
        assert row["file"]==name and re.fullmatch(r"[0-9a-f]{64}",row["sha256"])
        path=index.parent/"c90-continuous-admissions"/name
        assert path.is_file() and not path.is_symlink() and h(path)==row["sha256"]
        e=json.loads(path.read_text())
        assert e["record_type"]=="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSION/1"
        assert e["algebra"]==a and e["logical_class"]==k and e["source_head"]==HEAD and e["activation_head"]==ACTIVATION
        assert e["selectors"]==347 and e["verified_batches"]==22 and e["native_graph_sha256"]==GRAPHS[a][1]
        assert e["evaluator_sha256"]=="e9c63b0d329e165cf96a1de37ee324f52ed35a95201dae347c4c6a4a3f35384c"
        assert e["semantic_validation_status"]=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED"
        assert e["review"]=="NON_AUTHORING_READ_ONLY_ADVERSARY_AND_REFEREE_PASS"
        assert e["claim_limit"]=="BOUNDED_ENGINEERING_ADMISSION_ONLY"
        assert all(e[x] is False for x in ("quality_exposed","certification","independent_execution_attested","independent_scoring_performed","campaign_admission"))
        assert [b["batch"] for b in e["batch_evidence"]]==list(range(22))
        for i,b in enumerate(e["batch_evidence"]):
            assert b["count"]==min(16,347-16*i) and b["provenance"]==class_provenance(a,k,i)
            assert all(re.fullmatch(r"[0-9a-f]{64}",b[x]) for x in ("rows_sha256","selectors_sha256","receipt_sha256"))
        assert re.fullmatch(r"[0-9a-f]{64}",e["rows_sha256"])
        assert re.fullmatch(r"[0-9a-f]{64}",e["semantic_receipt_sha256"])
        assert re.fullmatch(r"[0-9a-f]{64}",e["completion_candidate_sha256"])
        result[(a,k)]=e["rows_sha256"]
    return result

def campaign_plan(output, protected_head):
    import re
    assert re.fullmatch(r"[0-9a-f]{40}", protected_head)
    assert ADMISSION_FILE.is_file() and h(ADMISSION_FILE)==ADMISSION_FILE_SHA256
    admitted=json.loads(ADMISSION_FILE.read_text())
    assert admitted['record_type']=="QTR_C90_SOFT_TROPICAL_CLASS0_ENGINEERING_ADMISSION/1"
    assert admitted['source_head']==HEAD and admitted['activation_head']==ACTIVATION
    assert admitted['engineering_shards_prior']==2 and admitted['engineering_shards_after_admission']==3
    assert admitted['algebra']=="soft_tropical_base_2" and admitted['logical_class']==0
    assert admitted['selectors']==347 and admitted['verified_batches']==22
    assert admitted['semantic_validation_status']=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED"
    assert admitted['rows_sha256']=="27e6c22ef819d6f92be45bfaf82b86d4763cb2ff34e9f370288a82d2292a3d09"
    assert admitted['quality_exposed'] is False and admitted['certification'] is False
    assert admitted['independent_scoring_performed'] is False
    assert admitted['matched_comparison_performed'] is False
    done={**PREVIOUS_ADMITTED, ("soft_tropical_base_2",0):admitted['rows_sha256']}
    extra=ADMISSION_FILE.parent / "QTR-C90-CLASS001-ADMISSION-001.json"
    assert h(extra)=="68b3a28f1e883c9aa4417c2e80e033985899a7379ba38754e3d426f70790d780"
    e=json.loads(extra.read_text())
    assert e["record_type"]=="QTR_C90_CLASS001_ENGINEERING_ADMISSION/1"
    assert e["source_head"]==HEAD and e["activation_head"]==ACTIVATION
    assert e["selectors"]==347 and e["verified_batches"]==22
    assert e["provider_rows"]==128 and e["local_rows"]==219
    assert e["engineering_shards_prior"]==3 and e["engineering_shards_after_admission"]==4
    assert all(e[k] is False for k in ("quality_exposed","certification","independent_execution_attested","independent_scoring_performed"))
    done[("sum_product_bsc_p_0_1",1)]=e["rows_sha256"]
    assert len(done)==4
    done=continuous_admissions(CONTINUOUS_INDEX,done)
    remaining=[]
    order=("sum_product_bsc_p_0_1","soft_tropical_base_2","min_plus_hamming")
    for algebra in order:
        for cls in range(256):
            if (algebra,cls) in done:continue
            remaining.append({
                "work_unit_id":f"{algebra}/class-{cls:03d}",
                "algebra":algebra,"logical_class":cls,
                "native_graph_sha256":GRAPHS[algebra][1],
                "selectors":347,"batch_size":16,"batch_count":22,
                "last_batch_size":11,
                "source_head":HEAD,"activation_head":ACTIVATION,
                "status":"NOT_ADMITTED__EXECUTION_UNVERIFIED",
                "quality_exposed":False
            })
    assert len(remaining)==768-len(done)
    assert len({x['work_unit_id'] for x in remaining})==len(remaining)
    result={
        "record_type":"QTR_C90_REMAINING_NATIVE_BATCH_WORK_INDEX/1",
        "governing_issue":"grandchallenge/QUANTUM-TECHNOLOGIES#114",
        "record_authority":"DERIVED_INDEX_ONLY__NOT_AN_EXECUTION_LEASE_OR_ADMISSION",
        "transport_protected_main_head":protected_head,
        "frozen_scientific_head":HEAD,"activation_head":ACTIVATION,
        "admission_evidence_relative_path":"evidence/QTR-C90-SOFT-CLASS0-ADMISSION-001.json",
        "admission_evidence_sha256":ADMISSION_FILE_SHA256,
        "class001_admission_evidence_sha256":h(extra),
        "previous_admissions":[
          {"work_unit_id":f"{alg}/class-{cls:03d}","rows_sha256":digest}
          for (alg,cls),digest in sorted(done.items())
        ],
        "admitted":len(done),"remaining":len(remaining),"total":768,
        "total_remaining_selectors":len(remaining)*347,
        "total_remaining_batches":len(remaining)*22,
        "max_batch_size":16,"frozen_final_semantic_validation_required":True,
        "provider_lease_established":False,"remote_execution_launched":False,
        "independent_scoring_performed":False,"quality_exposed":False,
        "scientific_promotion_authorized":False,
        "execution_location_policy":"C90_CHAD_CONTINUOUS_EXCEPTION__OTHER_QTR_COLAB_FIRST",
        "continuous_authority":"grandchallenge/QUANTUM-TECHNOLOGIES#114 comment 7264237221",
        "work_units":remaining
    }
    assert not output.exists(), "refuse overwrite or silent replacement"
    commit(output,(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print('C90_REMAINING_BATCH_WORK_INDEX_VERIFIED',len(remaining),'units',len(remaining)*22,'batches',len(remaining)*347,'selectors')


if __name__=='__main__':
    a=argparse.ArgumentParser()
    sub=a.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('plan');p.add_argument('selector_file',type=pathlib.Path);p.add_argument('output_dir',type=pathlib.Path);p.add_argument('--size',type=int,default=16);p.add_argument('--logical-class',type=int,required=True);p.add_argument('--algebra',choices=list(GRAPHS),required=True)
    p=sub.add_parser('verify');p.add_argument('batch_dir',type=pathlib.Path);p.add_argument('batch',type=int);p.add_argument('--evaluator',type=pathlib.Path,required=True);p.add_argument('--graph',type=pathlib.Path,required=True)
    p=sub.add_parser('join');p.add_argument('batch_dir',type=pathlib.Path);p.add_argument('output_file',type=pathlib.Path)
    p=sub.add_parser('campaign-plan');p.add_argument('output_file',type=pathlib.Path);p.add_argument('--protected-head',required=True)
    x=a.parse_args()
    if x.cmd=='plan':plan(x.selector_file,x.output_dir,x.size,x.logical_class,x.algebra)
    elif x.cmd=='verify':verify(x.batch_dir,x.batch,x.evaluator,x.graph)
    elif x.cmd=='join':join(x.batch_dir,x.output_file)
    else:campaign_plan(x.output_file,x.protected_head)
