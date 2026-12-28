import {createScene} from "./scene.js";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const el=(t,p={},...k)=>{const {data,aria,...r}=p,e=Object.assign(document.createElement(t),r);for(const n in data)e.dataset[n]=data[n];for(const n in aria)e.setAttribute("aria-"+n,aria[n]);e.append(...k.flat(9).filter(x=>x!=null&&x!==false));return e};
const icon=d=>{const s=document.createElementNS("http://www.w3.org/2000/svg","svg");s.setAttribute("viewBox","0 0 24 24");s.setAttribute("aria-hidden","true");const p=document.createElementNS(s.namespaceURI,"path");p.setAttribute("d",d);s.append(p);return s};
const CAM="M4 8h3.500L9 5.500h6L16.500 8H20v11H4zM12 16.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7z", TICK="M4 12.500l5 5L20 6.500", GO="M9 5l7 7-7 7";
const PREVIEW=$("meta[name=undertag-preview]")?.content;          // set only in the shareable preview build, which has no server
const still=matchMedia("(prefers-reduced-motion:reduce)"), wait=ms=>new Promise(r=>setTimeout(r,ms));

const LABELS={brand:"Brand",product:"What is it?",model:"Model or item number",made:"Date made",lot:"Lot, batch or date code",serial:"Serial number",upc:"Barcode number"};
const HINT={product:"baby swing, stroller, kettle",made:"2020, 2020-06 or 2020-06-14"};
const WORD={do_not_sell:"Do not sell",needs_check:"Needs a check",no_recall_found:"No recall found"}, KIND={do_not_sell:"stop",needs_check:"check",no_recall_found:"none"};
const PICKS=[["chair","High chair","Usually under the seat"],["crib","Crib","On the base under the mattress, or an end panel"],["toy","Soft toy","Sewn into a side or back seam"],["clothes","Clothing","At the neck, or inside a side seam"],["appliance","Appliance","On the back or the base"]];
const spotFor=k=>PICKS.find(p=>p[0]===k)[2];
const modelFor=(p="")=>/crib|cot|bassinet|sleeper|playard|bed/i.test(p)?"crib":/chair|seat|stool|swing|stroller|bouncer|walker/i.test(p)?"chair":/plush|teddy|bear|rattle|stuffed|doll|soft toy|monkey/i.test(p)?"toy":/gown|robe|pajama|shirt|hoodie|jacket|dress|sleepwear|onesie|cloth|sweat|coat/i.test(p)?"clothes":"appliance";

// Worked examples. The readings are scripted; the answers come from the real matcher.
const EXAMPLES=[
  {name:"Babyjoy high chair",note:"The model number is on a hidden label",item:{brand:"Babyjoy",product:"high chair"},
    label:{item:{model:"BB5656BE"},unsure:["model"],other:{model:"BB5656BF"}}},
  {name:"Midwest-CBK plush rattle",note:"A sewn-in label gives the batch",item:{brand:"Midwest-CBK",product:"plush monkey rattle"},label:{item:{lot:"00001281",made:"2013-04"},unsure:[],other:{}}},
  {name:"FunnyPaja kids robe",note:"You compare it with the recall notice",item:{brand:"FunnyPaja",product:"kids dressing gown"}},
  {name:"Hearth & Hand toy kitchen",note:"A similar recall is ruled out",item:{brand:"Hearth & Hand",product:"wooden toy kitchen",model:"324-08-1120"}},
];

/* ---------- state ---------- */
let item={},unsure=[],other={},sure=new Set(),confirmed=[],dismissed=[],photoUrl=null,example=null,sid=null,step="start",run=0;
const COUNT=$("#recalls").textContent;                           // kept current by the daily recall update
const G=createScene(+COUNT.replace(/\D/g,""));if(!G)document.documentElement.classList.add("nogl");
const go=o=>G&&Object.assign(G.to,{item:0,focus:0,rack:0,drop:0,tag:0,scan:0,zoom:0,speed:1},o);
const labelInfo=(i=item)=>({brand:i.brand||"Brand",rows:[["Model",i.model],["Made",i.made],...(i.lot?[["Batch",i.lot]]:[["Serial",i.serial]])]});
const setItem=(k,i)=>G?.setItem(k,i);

/* ---------- transitions ---------- */
function swap(fn,cls=""){
  const h=document.documentElement;
  if(!document.startViewTransition||still.matches||document.hidden)return fn();
  if(cls)h.classList.add(cls);const t=document.startViewTransition(fn);
  t.ready.catch(()=>{});t.updateCallbackDone.catch(()=>{});t.finished.catch(()=>{}).then(()=>cls&&h.classList.remove(cls));return t.updateCallbackDone}
addEventListener("pointerdown",e=>{const s=document.documentElement.style;s.setProperty("--x",e.clientX+"px");s.setProperty("--y",e.clientY+"px")},true);
function panel(nodes,back){fail("");return swap(()=>{$("#panel").replaceChildren(...nodes.filter(Boolean));scrollTo(0,0);$("#panel [tabindex='-1']")?.focus({preventScroll:true})},back?"back":"")}
const head=(t,p)=>[el("h1",{tabIndex:-1},t),p&&el("p",{className:"soft"},p)];
function fail(m){$("#err").textContent=m;$("#err").hidden=!m;if(m)scrollTo({top:0})}
const spot=t=>{$("#spot").textContent=t||""};
function photoOn(on){$("#shot").hidden=!on||!photoUrl;if(on&&photoUrl)$("#shot").src=photoUrl}

/* ---------- views ---------- */
let view="";
function route(first){const h=location.hash.slice(1),v=["check","items"].includes(h)||/^r-[0-9a-f]{40}$/.test(h)?h:"home",page=v.startsWith("r-")?"shared":v;if(v===view)return;view=v;
  const f=()=>{for(const id of["home","check","items","shared"])$("#"+id).hidden=id!==page;document.body.dataset.view=page;$("#receipt").open&&$("#receipt").close();
    $$("[data-nav]").forEach(a=>a.dataset.nav===v?a.setAttribute("aria-current","page"):a.removeAttribute("aria-current"));scrollTo(0,0);
    if(v==="home"){G?.mount($("#homeStage"));setItem("chair",labelInfo({brand:"Babyjoy",model:"BB5656BE",made:"",serial:""}));homeTag();homeScroll()}
    if(v==="check"){G?.mount($("#appStage"));if(step==="start")start();else if(step==="answer")render()}
    if(v==="items")items();if(page==="shared")shared(v.slice(2))};
  first===true?f():swap(f,"punch")}
addEventListener("hashchange",route);

function homeTag(){G?.setTag("stop",{words:["Do not","sell"],item:"Babyjoy high chair BB5656BE",back:"Recalled 27 February 2025. A baby could be trapped or suffocate."});G?.resetTag()}
function homeScroll(){if(view!=="home"||!G)return;const s=[...$$(".beats section")],m=innerHeight*(innerWidth<=820?.72:.5);let p=0;
  s.forEach((x,i)=>{const r=x.getBoundingClientRect(),y=m-r.top;if(y>=0)p=i+Math.min(1,y/r.height)});p=Math.max(0,p-.5);
  const f=G.smooth(p,.2,.85);go({item:p<2.480?1:0,focus:f,scan:p>1.550&&p<2.480?1:0,zoom:.55*G.smooth(p,1.3,1.9),rack:p>=2.480&&p<4.300?1:0,drop:p>3.450?1:0,tag:p>3.560?1:0,speed:1+2*G.smooth(p,2.5,3.4)})}
addEventListener("scroll",homeScroll,{passive:true});addEventListener("resize",homeScroll);

/* ---------- check: start ---------- */
const fileBtn=(t,cls="btn")=>el("label",{className:cls},el("input",{type:"file",accept:"image/*",onchange(){const f=this.files[0];this.value="";f&&photo(f)}}),icon(CAM),t);
function start(back){
  step="start";item={};unsure=[];other={};sure=new Set();confirmed=[];dismissed=[];photoUrl=null;example=null;sid=null;run++;photoOn(false);$("#beam").hidden=true;
  setItem("chair",{});go({item:1});spot("");
  const chips=PICKS.map(([k,n,w])=>el("button",{className:"chip",type:"button",aria:{pressed:false},onclick(){const on=this.getAttribute("aria-pressed")==="true";
    chips.forEach(c=>c.setAttribute("aria-pressed",false));if(on){go({item:1});return spot("")}this.setAttribute("aria-pressed",true);setItem(k,{});go({item:1,focus:1});spot(w);
    if(innerWidth<=820)scrollTo({top:0,behavior:still.matches?"auto":"smooth"})}},n));
  panel([...head("What are you checking?","Start with the whole item. If a label is needed, you'll be told which one."),
    el("div",{className:"col"},fileBtn("Photograph the item"),el("button",{className:"btn alt",onclick(){form(false)}},"Type the details")),
    el("section",{className:"block"},el("h2",{},"Where is the label on it?"),el("div",{className:"chips"},chips)),
    el("section",{className:"block"},el("h2",{},"Try an example"),el("div",{},EXAMPLES.map(x=>el("button",{className:"eg",onclick(){playExample(x)}},el("b",{},x.name),el("span",{},x.note),icon(GO))))),
    PREVIEW&&el("p",{className:"pre"},"This is a design preview. The examples use answers recorded from the real matcher; reading your own photos works at undertag.vercel.app.")],back)}

/* ---------- check: read ---------- */
async function post(path,body){
  if(PREVIEW)return recorded(path,body);
  let r;try{r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})}catch{throw Error("No connection. Check your signal and try again.")}
  const j=await r.json().catch(()=>({}));if(!r.ok)throw Error(j.error||"Something went wrong. Try again.");return j}
let tape;const keyOf=b=>JSON.stringify([Object.keys(LABELS).filter(k=>b.item[k]).map(k=>[k,b.item[k].toLowerCase()]),b.confirmed||[],b.dismissed||[]]);
async function recorded(path,body){if(path==="/api/read")throw Error("This preview can't read your own photos. Try an example, or use undertag.vercel.app.");
  tape||=await (await fetch("recorded.json")).json();const r=tape[keyOf(body)];if(!r)throw Error("This preview only has answers for its examples. Check any item at undertag.vercel.app.");return structuredClone(r)}
// Redrawing shrinks the photo and drops its location data before it leaves the phone.
async function shrink(file){
  const url=URL.createObjectURL(file),img=new Image();
  try{img.src=url;await img.decode()}catch{URL.revokeObjectURL(url);throw Error("That photo could not be opened. Try a JPEG or PNG.")}
  const k=Math.min(1,1800/Math.max(img.naturalWidth,img.naturalHeight)),c=el("canvas",{width:Math.round(img.naturalWidth*k),height:Math.round(img.naturalHeight*k)});
  c.getContext("2d").drawImage(img,0,0,c.width,c.height);URL.revokeObjectURL(url);return c.toDataURL("image/jpeg",.86)}
function reading(){step="busy";$("#beam").hidden=!photoUrl;photoOn(true);spot("");panel(head("Reading the label","Two AI models are reading it separately."))}
function merge(r){let changed=[];
  for(const k in r.item)if(r.item[k]){
    const same=(item[k]||"").toLowerCase()===r.item[k].toLowerCase();
    // Never overwrite what the person confirmed, but point out a disagreement.
    if(item[k]&&!same&&(k==="product"||sure.has(k))){if(k!=="product"){other[k]=r.item[k];if(!unsure.includes(k))unsure.push(k)}continue}
    if(!same){item[k]=r.item[k];changed.push(k)}
    if(!sure.has(k)||!same){unsure=unsure.filter(x=>x!==k);delete other[k];if(r.unsure.includes(k))unsure.push(k);if(r.other[k])other[k]=r.other[k]}}
  return changed.length||unsure.length}
async function photo(file){
  const me=++run;let message="";example=null;
  try{photoUrl=await shrink(file);if(me!==run)return;reading();go({});const r=await post("/api/read",{image:photoUrl});if(me!==run)return;
    if(!merge(r))message="Nothing new could be read from that photo. Try closer, in better light, or type the details."}
  catch(e){if(me!==run)return;message=e.message}
  $("#beam").hidden=true;await form(true);fail(message)}
async function playExample(x){const me=++run;example=x;item={...x.item};photoUrl=null;photoOn(false);setItem(modelFor(item.product),{brand:item.brand,rows:[["Model"],["Made"],["Batch"]]});
  reading();go({item:1,scan:x.item.model?1:0,focus:x.item.model?1:0});await wait(still.matches?200:1700);if(me===run)form(true)}
async function playLabel(){const me=++run,x=example;setItem(modelFor(item.product),labelInfo({...item,...x.label.item}));
  reading();go({item:1,focus:1,scan:1,zoom:1});await wait(still.matches?200:2600);if(me!==run)return;merge(x.label);form(true)}

/* ---------- check: confirm ---------- */
function form(fromPhoto,want){
  step="confirm";$("#beam").hidden=true;photoOn(true);
  const kind=modelFor(item.product),onLabel=!!(item.model||item.lot||item.serial||item.made);
  setItem(kind,labelInfo());go({item:photoUrl?0:1,focus:onLabel?1:0,zoom:onLabel?1:0});spot("");
  const field=k=>{const input=el("input",{id:"f-"+k,name:k,value:item[k]||"",placeholder:HINT[k]||"",maxLength:80,autocomplete:"off",autocapitalize:"off",spellcheck:false});
    const f=el("label",{className:"f"},LABELS[k],input);if(!unsure.includes(k))return f;
    if(!other[k])return el("div",{className:"unsure"},el("p",{},"This was hard to read. Check it against the label."),f);
    const opts=[item[k],other[k]].map(v=>el("button",{type:"button",aria:{pressed:false},onclick(){input.value=v;opts.forEach(o=>o.setAttribute("aria-pressed",o===this))}},v));
    return el("div",{className:"unsure"},el("p",{},"The two readers saw different things. Tap the one printed on the label."),el("div",{className:"pick"},opts),f)};
  const shown=Object.keys(LABELS).filter(k=>["brand","product"].includes(k)||item[k]||unsure.includes(k)||k===want||(!fromPhoto&&k==="model")),rest=Object.keys(LABELS).filter(k=>!shown.includes(k));
  shown.sort((a,b)=>unsure.includes(b)-unsure.includes(a));
  const f=el("form",{id:"form",onsubmit(e){e.preventDefault();submit(this)}},shown.map(field),rest.length?el("details",{},el("summary",{},"Add another detail"),el("div",{className:"in"},rest.map(field))):null,el("button",{className:"btn"},"Check for recalls"));
  const done=panel([...head(fromPhoto?"Does this match the item?":"Type what you know",fromPhoto?"One wrong character can change the answer.":"Brand and type of item are the minimum."),f,
    el("div",{className:"col"},!example&&fileBtn("Add a photo of the label","btn alt"),el("button",{className:"link",onclick(){start(true)}},"Start again"))]);
  return Promise.resolve(done).then(()=>want&&$("#f-"+want)?.focus())}
function submit(f){const old=JSON.stringify(item),o=new FormData(f);
  if(unsure.some(k=>other[k])&&!$$(".pick").every(p=>p.querySelector("[aria-pressed=true]")||unsure.some(k=>other[k]&&![item[k],other[k]].includes(o.get(k)))))return fail("Pick the reading that is printed on the label.");
  for(const[k,v]of o)item[k]=v.trim();
  if(!item.product&&!item.upc)return fail("Say what kind of item it is, for example \u201cstroller\u201d.");
  if(item.made&&!/^(19|20)\d\d(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$/.test(item.made))return fail("Write the date made as 2020, 2020-06 or 2020-06-14.");
  if(JSON.stringify(item)!==old){confirmed=[];dismissed=[]}unsure=[];other={};sure=new Set(Object.keys(item).filter(k=>item[k]));check()}

/* ---------- check: compare ---------- */
async function check(){
  const me=++run;step="busy";photoOn(false);spot("");go({rack:1,speed:7});
  const n=el("p",{className:"count",aria:{hidden:true}},COUNT);panel([...head("Checking every recall"),n]);
  let r,bad;try{[r]=await Promise.all([post("/api/check",{item,confirmed,dismissed}),wait(still.matches?0:1300)])}catch(e){bad=e.message}
  if(me!==run)return;if(bad){await form(false);return fail(bad)}
  const left=r.findings.length;go({rack:1,drop:1,speed:7});
  if(!still.matches){const t0=performance.now(),ms=750;await new Promise(done=>(function f(t){const k=Math.min(1,(t-t0)/ms);n.textContent=Math.round(r.recalls+(left-r.recalls)*(1-(1-k)**3)).toLocaleString("en-US");k<1&&me===run?requestAnimationFrame(f):done()})(t0))}
  if(me!==run)return;last=r;save(r);render()}
let last=null;

/* ---------- check: answer ---------- */
const nice=d=>new Date(d+"T12:00").toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"});
const name=i=>[i.brand,i.product].filter(Boolean).join(" ")||"Barcode "+i.upc;
const link=u=>/^https?:/i.test(u||"")?u:"#";
const reasons=l=>el("ul",{},l.map(t=>el("li",{},icon(TICK),el("span",{},t))));
function recall(f,compare){return el("article",{className:"recall block"},
  f.image&&!PREVIEW?el("img",{src:f.image,alt:"Photo from the recall notice",loading:"lazy",referrerPolicy:"no-referrer",onerror(){this.remove()}}):null,
  el("h2",{},f.title),el("p",{className:"small soft"},"Recalled "+nice(f.date)),reasons(f.reasons),
  compare?el("p",{},f.description+(f.description.length>=600?"\u2026":"")):null,
  !compare&&f.hazard?el("p",{},el("b",{},"Hazard: "),f.hazard+(f.hazard.length>=400?"\u2026":"")):null,f.state==="match"&&f.remedy?el("p",{},el("b",{},"What to do: "),f.remedy+(f.remedy.length>=500?"\u2026":"")):null,
  el("a",{href:link(f.url),target:"_blank",rel:"noopener"},"Read the official recall"))}
// Complaints that are not official recalls. The server can add `reports: [{title,url,source,date}]`; they never change the answer.
function warnings(r){if(!r.reports?.length)return null;return el("section",{className:"warn"},el("h2",{},"Unconfirmed reports"),el("p",{className:"small soft"},r.sample||"People have raised these online. They are not official recalls and did not change the answer."),
  el("ul",{},r.reports.map(x=>el("li",{},x.url?el("a",{href:link(x.url),target:"_blank",rel:"noopener"},x.title):x.title,el("br"),el("span",{className:"small soft"},[x.source,x.date].filter(Boolean).join(", "))))))}
let turnTimer;
function render(){
  const r=last;if(!r||step==="start")return start();step="answer";clearTimeout(turnTimer);photoOn(false);
  const kind=KIND[r.verdict],top=r.findings[0],look=r.askFor==="look",asks=["model","made","lot","serial","brand"].includes(r.askFor);
  const line={stop:"This item matches a recall. It is illegal to sell recalled products in the US.",check:"Keep it off sale until this is answered.",none:"Nothing matched the details you gave. That does not mean the item is safe."}[kind];
  G?.setTag(kind,{words:{stop:["Do not","sell"],check:["Needs","a check"],none:["No recall","found"]}[kind],item:name(item),back:`Checked against ${r.recalls.toLocaleString("en-US")} recalls, up to ${nice(r.latest)}.`});G?.resetTag();
  setItem(modelFor(item.product),labelInfo());go({tag:1,rack:0,drop:1});spot("");
  if(kind==="check"&&asks){const k=modelFor(item.product),me=run;turnTimer=setTimeout(()=>{if(me===run&&view==="check"&&step==="answer"){go({item:1,focus:1});spot(r.question.includes("The recall says:")?"The label to look for":spotFor(k))}},still.matches?0:2300)}
  const out=[el("div",{className:"verdict "+kind},el("h1",{tabIndex:-1},WORD[r.verdict]),el("p",{},line))];
  if(kind==="check"){
    const[q,quote]=r.question.split(" The recall says: "),acts=el("div",{className:"col"});
    if(r.askFor==="scope")acts.append(el("a",{className:"btn",href:"https://www.nhtsa.gov/recalls",target:"_blank",rel:"noopener"},"Check car seat recalls"));
    else if(look)acts.append(el("button",{className:"btn",onclick(){confirmed.push(top.id);check()}},"Yes, it is the same"),el("button",{className:"btn alt",onclick(){dismissed.push(top.id);check()}},"No, it is different"));
    else acts.append(example?.label?el("button",{className:"btn",onclick:playLabel},icon(CAM),"Read the example label"):fileBtn("Photograph the label"),el("button",{className:"btn alt",onclick(){form(false,r.askFor)}},"Type it in"));
    out.push(el("h2",{},look?"Is it this product?":q),look&&el("p",{className:"soft"},"Compare your item with the recall notice below."),quote&&el("p",{className:"quote"},"The recall notice says: "+quote),acts,el("p",{className:"small soft"},"Can't tell? Keep it off sale."))}
  if(kind!=="none")(kind==="stop"?r.findings.filter(f=>f.state==="match"):r.findings).slice(0,kind==="stop"||look?1:3).forEach(f=>out.push(recall(f,look)));
  if(r.excludedCount)out.push(el("section",{className:"block"},el("h2",{},"Recalls ruled out"),r.excluded.map(f=>el("p",{},el("a",{href:link(f.url),target:"_blank",rel:"noopener"},f.title),el("br"),el("span",{className:"small soft"},f.reasons.at(-1))))));
  out.push(warnings(r),el("div",{className:"block"},el("div",{className:"col"},el("button",{className:kind==="check"?"btn alt":"btn",onclick(){start(true)}},"Check another item"),el("button",{className:"btn alt",onclick(){receipt(load().find(x=>x.id===sid)||entry(r))}},"Show receipt")),
    el("button",{className:"link",onclick(){form(false)}},"Correct the details")));
  panel(out)}

/* ---------- checked items: kept in this browser only ---------- */
const KEY="undertag.items.v1";let mem=[];
const load=()=>{try{const v=JSON.parse(localStorage.getItem(KEY)||"[]");return Array.isArray(v)?v:mem}catch{return mem}};
const store=l=>{mem=l;try{localStorage.setItem(KEY,JSON.stringify(l))}catch{}};
const entry=r=>{const f=r.findings.find(x=>x.state==="match")||r.findings[0]||r.excluded[0];return{id:sid,item:{...item},confirmed:[...confirmed],dismissed:[...dismissed],verdict:r.verdict,reasons:r.verdict==="no_recall_found"?(r.excluded[0]?.reasons.slice(-1)||[]):f?.reasons||[],title:r.verdict==="no_recall_found"?"":f?.title||"",url:r.verdict==="no_recall_found"?"":f?.url||"",recalls:r.recalls,latest:r.latest,canShare:r.canShare,at:Date.now()}};
function save(r){sid||=Date.now().toString(36);store([entry(r),...load().filter(x=>x.id!==sid)].slice(0,300))}
let filter="all";
function items(note){const all=load(),list=all.filter(x=>filter==="all"||x.verdict===filter),B=$("#itemsBody");
  if(!all.length){B.innerHTML='<h1>Checked items</h1><div class="empty"><svg viewBox="0 0 200 190" aria-hidden="true"><path d="M100 0v52" stroke="var(--ink)" stroke-width="2"/><path d="M66 34h68l26 26v128H40V60z" fill="var(--stage)"/><circle cx="100" cy="58" r="10" fill="var(--bg)"/></svg><h2>Nothing on the rail yet</h2><p>Every item you check hangs here with its answer and the date, kept on this device only.</p><a class="btn" href="#check">Check an item</a></div>';return}
  B.replaceChildren(el("h1",{},"Checked items"),el("div",{className:"bar"},el("div",{className:"chips"},[["all","All"],...Object.entries(WORD)].map(([k,n])=>el("button",{className:"chip",aria:{pressed:filter===k},onclick(){filter=k;items()}},`${n} ${k==="all"?all.length:all.filter(x=>x.verdict===k).length}`))),
    el("button",{className:"btn alt",onclick:recheck},"Check all again")),
    el("p",{className:"small soft",role:"status",style:"margin-top:14px"},note||"Kept on this device only. Check them again when new recalls come out."),
    el("ul",{className:"rack"},list.map(x=>el("li",{},el("button",{className:"hang "+KIND[x.verdict],onclick(){receipt(x)}},el("div",{},el("b",{},WORD[x.verdict]),el("span",{},name(x.item))),x.was?el("small",{className:"changed"},"Was "+WORD[x.was].toLowerCase()):el("small",{},new Date(x.at).toLocaleDateString("en-US",{month:"short",day:"numeric"})))))))}
async function recheck(){this.disabled=true;this.textContent="Checking\u2026";const l=load();let changed=0,failed=0;const keep=[item,confirmed,dismissed,sid];
  for(const x of l)try{const r=await post("/api/check",{item:x.item,confirmed:x.confirmed,dismissed:x.dismissed});[item,confirmed,dismissed,sid]=[x.item,x.confirmed,x.dismissed,x.id];const n=entry(r);delete x.was;if(n.verdict!==x.verdict){n.was=x.verdict;changed++}if(x.share){x.earlier=x.share;delete x.share}Object.assign(x,n)}catch{failed++}
  [item,confirmed,dismissed,sid]=keep;store(l);if(view==="items")items(`${changed?`${changed} ${changed===1?"answer has":"answers have"} changed.`:"No answers changed."}${failed?` ${failed} could not be checked. Try again.`:""}`)}

/* ---------- receipt ---------- */
const shareUrl=id=>location.origin+location.pathname+"#r-"+id;
function slip(x,...actions){const when=new Date(x.at).toLocaleString("en-US",{month:"short",day:"numeric",year:"numeric",hour:"numeric",minute:"2-digit",...(x.share&&{timeZoneName:"short"})});
  const rows=[...Object.keys(LABELS).filter(k=>x.item[k]).map(k=>[k==="product"?"Item":LABELS[k],x.item[k]]),["Checked",when],["Recall list",`${x.recalls.toLocaleString("en-US")}, up to ${nice(x.latest)}`]];
  const text=["Undertag check: "+WORD[x.verdict],...rows.map(r=>r.join(": ")),...(x.reasons.length?["Why: "+x.reasons.join("; ")]:[]),x.url,x.share?"Receipt: "+shareUrl(x.share):"",x.verdict==="no_recall_found"?"This does not mean the item is safe.":""].filter(Boolean).join("\n");
  return el("div",{className:"slip"},el("h2",{},"Undertag receipt"),el("div",{className:"word "+KIND[x.verdict]},el("h2",{},WORD[x.verdict])),
    el("dl",{},rows.map(([k,v])=>[el("dt",{},k),el("dd",{},v)])),
    x.reasons.length?el("ul",{},x.reasons.map(t=>el("li",{},t))):null,x.url?el("a",{href:link(x.url),target:"_blank",rel:"noopener"},x.title):null,
    x.verdict==="no_recall_found"?el("p",{},"This does not mean the item is safe."):null,
    x.share?el("p",{className:"small"},"Stored on Hippius, Bittensor subnet 75. The link is this receipt's fingerprint, so any change to it would show."):null,
    actions.map(a=>typeof a==="function"?a(text):a))}
const copy=async(b,t)=>{try{await navigator.clipboard.writeText(t);b.textContent="Copied"}catch{b.textContent="Copying is blocked here"}};
async function share(x,b,d){const note=d.querySelector("[role=status]");b.disabled=true;b.textContent="Saving\u2026";note.textContent="";
  try{const{receipt:{id,at,verdict,reasons,title,url,recalls,latest}}=await post("/api/check",{item:x.item,confirmed:x.confirmed,dismissed:x.dismissed,save:true});
    // The server checks again before it signs off, so show what it saved.
    Object.assign(x,{share:id,at:Date.parse(at),verdict,reasons,title,url,recalls,latest});store(load().map(y=>y.id===x.id?x:y));if(view==="items")items();if(d.open)receipt(x)}
  catch(e){b.disabled=false;b.textContent="Get a link to share";note.textContent=e.message}}
function receipt(x){const d=$("#receipt");
  d.replaceChildren(slip(x,
    x.share?el("button",{className:"btn",async onclick(){const u=shareUrl(x.share);if(navigator.share&&matchMedia("(pointer:coarse)").matches)try{return await navigator.share({title:"Undertag receipt",url:u})}catch(e){if(e.name==="AbortError")return}copy(this,u)}},"Share link"):
    x.canShare?el("button",{className:"btn",onclick(){share(x,this,d)}},"Get a link to share"):null,
    x.canShare&&!x.share?el("p",{className:"small"},"This saves the details above online. Anyone with the link can see them, and they can't be edited."):null,
    x.earlier&&!x.share?el("a",{className:"small",href:"#r-"+x.earlier},"Open the receipt you shared before"):null,
    el("p",{className:"small",role:"status"}),
    t=>el("button",{className:x.share||x.canShare?"btn alt":"btn",onclick(){copy(this,t)}},"Copy receipt"),
    el("button",{className:"btn alt",onclick(){d.close()}},"Close"),
    el("button",{className:"link",onclick(){store(load().filter(y=>y.id!==x.id));d.close();if(view==="items")items()}},"Remove from checked items")));
  d.open||d.showModal()}
async function shared(id){const box=$("#shared"),mine=()=>view==="r-"+id;box.replaceChildren(el("p",{role:"status"},"Fetching the receipt\u2026"));
  try{const r=await fetch("/api/receipt?id="+id).catch(()=>{throw Error("No connection. Check your signal and try again.")}),j=await r.json().catch(()=>({}));if(!r.ok)throw Error(j.error||"Something went wrong. Try again.");
    if(mine())box.replaceChildren(slip({...j,share:id},t=>el("button",{className:"btn",onclick(){copy(this,t)}},"Copy receipt"),el("a",{className:"btn alt",href:"#check"},"Check an item")))}
  catch(e){if(mine())box.replaceChildren(el("h1",{},"Receipt not available"),el("p",{role:"status"},e.message),el("a",{className:"btn",href:"#check"},"Check an item"))}}
$("#receipt").addEventListener("click",e=>{if(e.target===e.currentTarget)e.currentTarget.close()});

$("#heroExample").onclick=()=>{step="start";location.hash="check";setTimeout(()=>playExample(EXAMPLES[0]),still.matches?50:750)};
// Label and tag faces are drawn on canvas, so the fonts have to be ready first.
Promise.race([Promise.all(["700 90px 'Barlow Semi Condensed'","500 40px Barlow","600 40px Barlow"].map(f=>document.fonts.load(f))),wait(2500)]).catch(()=>{}).then(()=>route(true));
if(new URLSearchParams(location.search).has("test"))window.UT={G,EXAMPLES};
