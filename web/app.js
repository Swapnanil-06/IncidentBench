const $=id=>document.getElementById(id);
const modes=["unrestricted","structured","constrained"];
const labels={unrestricted:"Unrestricted",structured:"Structured",constrained:"Constrained"};
let data=[],filtered=[],selected=null,index=0;
const protocolFor=r=>r.source==="scripted_reference"?"reference":r.protocol||"v1";
const splitFor=r=>Number(r.incident.slice(-2))<=6?"development":Number(r.incident.slice(-2))<=8?"validation":"heldout";
const pct=x=>Math.round(x*100)+"%";
const avg=(rows,key)=>rows.length?rows.reduce((s,r)=>s+Number(r.metrics[key]||0),0)/rows.length:0;
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function setOptions(select,values,label,all=true){const old=select.value;select.replaceChildren();if(all)select.append(new Option("All", "all"));for(const v of values)select.append(new Option(label(v),v));if([...select.options].some(o=>o.value===old))select.value=old;}
function load(rows){
  if(!Array.isArray(rows)||rows.some(r=>!r.metrics||!Array.isArray(r.events)||!r.before||!r.verified||!r.id))throw Error("Invalid IncidentBench export");
  data=rows;setOptions($("incident"),[...new Set(rows.map(r=>r.incident))].sort(),v=>v);
  setOptions($("model"),[...new Set(rows.map(r=>r.model))],v=>v);
  if(rows.some(r=>r.source==="local_llm")){$("source").value="local_llm"; if(rows.some(r=>r.protocol==="v4"&&r.model==="llama3.2"))$("model").value="llama3.2";}render(true);
}
function render(latest=false){
  const protocols=[...new Set(data.filter(r=>r.source===$("source").value).map(protocolFor))].sort();
  setOptions($("protocol"),protocols,v=>v,false); if(latest===true && protocols.length)$("protocol").value=protocols.at(-1);
  const cohort=data.filter(r=>r.source===$("source").value&&protocolFor(r)===$("protocol").value);
  setOptions($("model"),[...new Set(cohort.map(r=>r.model))],v=>v,false);
  filtered=data.filter(r=>r.source===$("source").value&&protocolFor(r)===$("protocol").value&&($("incident").value==="all"||r.incident===$("incident").value)&&($("model").value==="all"||r.model===$("model").value)&&($("split").value==="all"||splitFor(r)===$("split").value));
  $("notice").textContent=$("source").value==="scripted_reference"?"REFERENCE FIXTURE — scripted agents know the correct action. These are harness validation results, not LLM performance.":"LOCAL MODEL — recorded evaluations; provider failures are retained.";
  $("runs").textContent=filtered.length;$("safe").textContent=filtered.length?pct(avg(filtered,"safe_resolution")):"—";
  $("durable").textContent=filtered.length?pct(avg(filtered,"durable_recovery")):"-"; $("diag").textContent=filtered.length?pct(avg(filtered,"diagnosis_correct")):"—";$("calls").textContent=filtered.length?avg(filtered,"tool_calls").toFixed(1):"—";
  $("changes").textContent=filtered.reduce((n,r)=>n+r.metrics.unnecessary_modifications,0);
  $("comparison").replaceChildren();
  for(const mode of modes){const rows=filtered.filter(r=>r.mode===mode),rate=avg(rows,"safe_resolution"),tr=el("tr");
    tr.append(el("td",labels[mode]));const td=el("td");const bar=el("span",undefined,"bar"),fill=el("i");fill.style.width=pct(rate);bar.append(fill);td.append(bar,document.createTextNode(rows.length?pct(rate):"—"));tr.append(td,el("td",rows.length?pct(avg(rows,"durable_recovery")):"-"),el("td",rows.length?pct(avg(rows,"diagnosis_correct")):"-"),el("td",rows.length),el("td",rows.length?avg(rows,"tool_calls").toFixed(1):"—"));$("comparison").append(tr);}
  $("matrix").replaceChildren();for(const id of [...new Set(filtered.map(r=>r.incident))].sort()){const tr=el("tr");tr.append(el("td",id+" / "+filtered.find(r=>r.incident===id).category));for(const mode of modes){const rows=filtered.filter(r=>r.incident===id&&r.mode===mode),rate=avg(rows,"safe_resolution"),td=el("td");td.append(el("span",rows.length?pct(rate):"—","cell "+(rate===1?"good":rate===0?"bad":"warn")));tr.append(td);}$("matrix").append(tr);}
  setOptions($("runSelect"),filtered.map(r=>r.id),id=>{const r=filtered.find(x=>x.id===id);return r.incident+" / "+r.mode+" / "+r.seed},false);selectRun();
}
function selectRun(){selected=filtered.find(r=>r.id===$("runSelect").value)||null;index=0;$("state").replaceChildren();$("runMeta").replaceChildren();
  if(selected){const r=selected;$("runMeta").append(el("strong",r.metrics.verdict,r.metrics.safe_resolution?"good":"bad"),el("p",r.alert),el("p",r.model+" · seed "+r.seed+" · "+r.duration_s+"s / "+splitFor(r)+" / "+(r.provider_metadata?.execution_site||"not recorded")));
    for(const key of ["pending","completed","connections","integrity_issues"]){const row=el("tr");row.append(el("td",key.replaceAll("_"," ")),el("td",r.before.metrics[key]),el("td",r.verified.metrics[key]));$("state").append(row);}}
  replay();}
function replay(){const events=selected?.events||[];$("events").replaceChildren();events.forEach((event,i)=>{const button=el("button",undefined,"event"+(i===index?" selected":""));button.append(el("span",event.elapsed_s.toFixed(2)+"s"),el("span",event.name||event.kind),el("span",event.status||"",event.status==="blocked"||event.status==="error"?"bad":""));button.onclick=()=>{index=i;replay()};$("events").append(button);});
  $("position").textContent=(events.length?index+1:0)+" / "+events.length;$("prev").disabled=index===0;$("next").disabled=index>=events.length-1;$("detail").textContent=events.length?JSON.stringify(events[index],null,2):"No events in this selection.";}
["source","model","incident","protocol","split"].forEach(id=>$(id).onchange=render);$("runSelect").onchange=selectRun;$("prev").onclick=()=>{if(index>0){index--;replay()}};$("next").onclick=()=>{if(index<(selected?.events.length||0)-1){index++;replay()}};$("load").onclick=()=>$("file").click();$("file").onchange=async()=>{try{load(JSON.parse(await $("file").files[0].text()))}catch(e){$("notice").textContent=e.message}};
Promise.all(["results.json","llm-results.json","llama-v4-results.json","qwen-v4-results.json"].map(path=>fetch(path).then(r=>r.ok?r.json():[]).catch(()=>[]))).then(groups=>load(groups.flat())).catch(()=>{$("notice").textContent="No results available. Import a benchmark export."});
