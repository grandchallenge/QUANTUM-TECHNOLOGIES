"""Loopback-only read-only projection of the supervisor's metadata snapshot."""
import json,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
PAGE=b"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GCL QTR / C90 live execution</title><style>
:root{color-scheme:dark}body{font:15px system-ui;background:#0e1520;color:#e1e8ef;margin:0;padding:24px}main{max-width:1000px;margin:auto}h1{font-size:22px}h2{font-size:14px;color:#b6c3d2;font-weight:500}small{color:#b6c3d2}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.card{background:#182331;border:1px solid #344050;border-radius:8px;padding:16px}strong{font-size:25px;display:block;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.bar{height:8px;background:#354253;border-radius:4px;overflow:hidden;margin:10px 0}.bar span{display:block;height:100%;background:#8ac8b6;width:0}#classid{font-size:18px}#state{font-size:17px}#fresh{color:#e4bc6c}footer{margin-top:18px}a{color:#a3c9e9}section{margin:12px 0}dt{color:#b6c3d2}dd{margin:0 0 8px}dl{display:grid;grid-template-columns:1fr 1fr;gap:8px}#reason{overflow-wrap:anywhere}
</style><main><h1>GCL / QTR C90 execution</h1><small id="fresh">Connecting to local supervisor...</small>
<section class="card"><h2>Campaign: protected engineering admission</h2><strong id="admitted">-- / 768</strong><div class="bar"><span id="campaignbar"></span></div><small id="pending"></small></section>
<section class="card"><h2>Current logical class</h2><strong id="classid">--</strong><p id="state">--</p><strong id="classcount">--</strong><div class="bar"><span id="classbar"></span></div><small id="batch"></small><p id="reason"></p><p id="providers"></p></section>
<div class="grid"><div class="card"><h2>Active workers</h2><strong id="workers">--</strong><small>Maximum two CHAD, low CPU priority</small></div><div class="card"><h2>Peak local worker RAM</h2><strong id="rss">--</strong><small>Ceiling 3 GiB per worker</small></div><div class="card"><h2>Available host RAM</h2><strong id="ram">--</strong><small>Reserve 8 GiB</small></div><div class="card"><h2>Physical SSD free</h2><strong id="disk">--</strong><small id="workspace"></small></div><div class="card"><h2>Durable new local rows</h2><strong id="rows">--</strong><small id="rate"></small></div><div class="card"><h2>Awaiting admission / blocked</h2><strong id="backlog">--</strong><small>Backlog ceiling 2 classes</small></div></div>
<footer><small>Quality-blind operational metadata. Provisional rows are not verified. Engineering admission is not scientific scoring or certification. <a href="http://127.0.0.1:8766/">Existing private CONTROL console</a>.</small></footer>
<script>
const $=id=>document.getElementById(id), set=(id,v)=>$(id).textContent=v, gib=n=>Number.isFinite(n)?(n/1073741824).toFixed(2)+" GiB":"--";
async function tick(){try{const res=await fetch("/status.json",{cache:"no-store"});if(!res.ok)throw Error("unavailable");const s=await res.json();const age=(Date.now()-Date.parse(s.updated_utc))/1000;
set("fresh",(age>90?"STALE / ":"Live / ")+s.updated_utc+" ("+Math.max(0,Math.round(age))+"s old)");
set("admitted",s.admitted+" / 768");$("campaignbar").style.width=(100*s.admitted/768)+"%";set("pending",(768-s.admitted)+" classes remain in protected roster");
set("classid",s.class_id||"No active class");set("state",s.phase+(age>90?" (stale)":""));set("classcount",(s.class_verified||0)+" / 347 verified");$("classbar").style.width=(100*(s.class_verified||0)/347)+"%";
set("batch",s.active_batches?.length>1?"Batches "+s.active_batches.map(x=>String(x.batch).padStart(3,"0")).join(", ")+", "+(s.batch_provisional||0)+" provisional rows":s.batch===null?"No active batch":"Batch "+String(s.batch).padStart(3,"0")+" / 021, "+(s.batch_provisional||0)+" provisional rows, attempt "+(s.attempt||1));set("reason",s.reason||"");set("providers",(s.provider_lanes||[]).map(x=>x.class_id+": "+x.phase+" ("+x.verified_rows+"/347; "+x.updated_utc+")").join(" | "));
set("workers",age>90?"Unknown":s.workers);set("rss",gib(s.worker_rss_bytes));set("ram",gib(s.available_bytes));set("disk",gib(s.physical_free_bytes));set("workspace","Workspace "+gib(s.workspace_free_bytes));
set("rows",s.durable_local_rows||0);const rate=s.durable_runtime_seconds>0?s.durable_local_rows*3600/s.durable_runtime_seconds:0;set("rate",rate>0?rate.toFixed(1)+" rows / evaluator-hour":"Awaiting measured throughput");
set("backlog",(s.awaiting_admission||0)+" / "+(s.blocked_classes||0));
}catch(e){set("fresh","OFFLINE / status unavailable; last displayed snapshot may be stale");set("workers","Unknown");}}
tick();setInterval(tick,5000);
</script></main></html>"""
def serve(status,port=8768):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path=="/":
                raw=PAGE;kind="text/html; charset=utf-8"
            elif self.path=="/status.json":
                try:
                    if status.is_symlink():raise ValueError("linked status")
                    raw=status.read_bytes()
                    if len(raw)>16384:raise ValueError("oversized status")
                    if json.loads(raw).get("record_type")!="QTR_C90_LIVE_STATUS/1":raise ValueError("status schema")
                except (OSError,ValueError):self.send_error(503);return
                kind="application/json"
            else:self.send_error(404);return
            self.send_response(200);self.send_header("Content-Type",kind)
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server
