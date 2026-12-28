"use strict";
const $=s=>document.querySelector(s);
const STAR="αγαπημένα";
let root=null, removed=[], nextId=1, meta={}, rev=0;           // όλα αυτά αποθηκεύονται στον browser
let undoStack=[], tab="lib", page=0, query="", loose=false, prefer="";
let dupSel=new Set(), linkSel=new Set(), links=null;
let view={type:"all"}, sel=new Set(), openIds=new Set(), sort="manual", limit=200, lastClick=null;

function el(tag,props,...kids){
  const e=document.createElement(tag);
  for(const[k,v]of Object.entries(props||{})){ if(v==null)continue; if(k.startsWith("on"))e[k]=v; else if(k in e&&k!=="list")e[k]=v; else e.setAttribute(k,v); }
  for(const k of kids.flat(3)) if(k!=null&&k!==false) e.append(k);
  return e;
}
const btn=(text,fn,main)=>el("button",{type:"button",onclick:fn,className:main===true?"main":main||""},text);
let sayT=0;
const say=t=>{clearTimeout(sayT);$("#msg").textContent=t;$("#msgbar").classList.toggle("on",!!t);if(t)sayT=setTimeout(()=>say(""),Math.max(6000,t.length*90))};
/* check(): επιστρέφει κείμενο λάθους ή "" όταν όλα είναι εντάξει */
function ask(text,extra,o={}){
  return new Promise(res=>{
    const d=$("#dlg"); $("#dlgText").textContent=text; $("#dlgExtra").replaceChildren(...[].concat(extra||[])); $("#dlgErr").textContent="";
    $("#dlgOk").textContent=o.ok||T$("Ναι, συνέχισε"); let open=true;
    const end=v=>{if(!open)return;open=false;if(d.open)d.close();res(v)};
    $("#dlgForm").onsubmit=e=>{e.preventDefault();const err=o.check?o.check():"";if(err){$("#dlgErr").textContent=err;return}end(true)};
    $("#dlgNo").onclick=()=>end(false); d.onclose=()=>{if(!d.open)end(false)};
    d.showModal(); const f=$("#dlgExtra").querySelector("[data-first]"); if(f){f.focus();f.select&&f.select()} else $("#dlgNo").focus();
  });
}

/* ---------- αποθήκευση μέσα στον browser ---------- */
let dbP=null, pending=0, chain=Promise.resolve(), channel=null;
function db(){return dbP||(dbP=new Promise((ok,no)=>{const r=indexedDB.open("veaglebookmarks",1);r.onupgradeneeded=()=>r.result.createObjectStore("kv");r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);r.onblocked=()=>no(new Error("blocked"))}))}
async function readLib(){const d=await db();return new Promise((ok,no)=>{const r=d.transaction("kv").objectStore("kv").get("lib");r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function writeLib(){
  const d=await db();
  return new Promise((ok,no)=>{
    let clash=false; const t=d.transaction("kv","readwrite"), s=t.objectStore("kv"), g=s.get("lib");
    g.onsuccess=()=>{ if((g.result?.rev||0)!==rev){clash=true;return} s.put({rev:rev+1,root,removed,nextId,meta},"lib") };
    t.oncomplete=()=>{if(!clash)rev++;ok(!clash)}; t.onerror=t.onabort=()=>no(t.error);
  });
}
function save(){
  pending++;
  chain=chain.then(async()=>{
    try{
      if(await writeLib()){warn("");channel?.postMessage(rev)}
      else{await load();say(T$("Η βιβλιοθήκη είχε αλλάξει σε άλλη καρτέλα. Φόρτωσα εκείνη την εκδοχή. Η τελευταία σου αλλαγή εδώ δεν κρατήθηκε, κάν' την ξανά."));render()}
    }catch(e){warn(T$("⚠ Ο browser δεν με αφήνει να αποθηκεύσω. Οι αλλαγές θα χαθούν αν κλείσεις τη σελίδα. Πήγαινε στο «Αρχείο και αντίγραφα» και κατέβασε το αρχείο σου τώρα."))}
    finally{pending--}
  });
  return chain;
}
let failed=false;
function warn(t){failed=!!t;const w=$("#warnbar");w.hidden=!t;w.textContent=t}
async function load(){
  const s=await readLib();
  root=s?.root||null; removed=s?.removed||[]; nextId=s?.nextId||1; meta=s?.meta||{}; rev=s?.rev||0;
  undoStack=[]; sel.clear(); dupSel.clear(); linkSel.clear(); undoState();
  if(view.type==="folder"&&!(root&&index().has(view.id)))view={type:"all"};
}
async function refresh(){ // άλλαξε κάτι σε άλλη καρτέλα;
  if(pending||failed||$("#dlg").open)return;
  try{const s=await readLib();if((s?.rev||0)!==rev&&!pending&&!$("#dlg").open){await load();say(T$("Ενημερώθηκε από άλλη καρτέλα."));render()}}catch(e){}
}

/* ---------- ανάγνωση αρχείου ---------- */
function attrsOf(e){const o={};for(const a of e.attributes)o[a.name]=a.value;return o}
function parse(text){
  const doc=new DOMParser().parseFromString(text,"text/html");
  const top={id:0,name:"",attrs:{},kids:[]};
  const byDl=new Map(); let pend=null, last=null;
  for(const n of doc.body.querySelectorAll("h3,dl,a,dd,hr")){
    let p=n.parentElement; while(p&&p.tagName!=="DL")p=p.parentElement;
    const parent=(p&&byDl.get(p))||top;
    if(n.tagName==="DD"){const t=[...n.childNodes].filter(c=>c.nodeType===3).map(c=>c.textContent).join("").trim();if(t&&last)last.desc=t}
    else if(n.tagName==="HR"){parent.kids.push({id:nextId++,sep:true})}
    else if(n.tagName==="H3"){pend=last={id:nextId++,name:n.textContent,attrs:attrsOf(n),kids:[]};parent.kids.push(pend)}
    else if(n.tagName==="DL"){byDl.set(n,pend||parent);pend=null}
    else if(n.hasAttribute("href")){last={id:nextId++,title:n.textContent,url:n.getAttribute("href"),attrs:attrsOf(n)};delete last.attrs.href;parent.kids.push(last)}
  }
  return top;
}
const isFolder=n=>!!n.kids;
function walk(node,path,fn){
  for(const k of node.kids){ if(isFolder(k)){fn(k,path,node);walk(k,path.concat(k.name),fn)} else fn(k,path,node) }
}
function bookmarks(){const out=[];walk(root,[],(n,path,parent)=>{if(n.url!=null)out.push({n,path,parent})});return out}
function folders(){const out=[];walk(root,[],(n,path,parent)=>{if(isFolder(n))out.push({n,path:path.concat(n.name),parent})});return out}
function index(){const m=new Map([[0,{n:root,path:[],parent:null}]]);walk(root,[],(n,path,parent)=>m.set(n.id,{n,path,parent}));return m}
const countIn=f=>f.kids.reduce((s,k)=>s+(isFolder(k)?countIn(k):k.sep?0:1),0);
const pathText=p=>p.length?p.join(" › "):T$("(χωρίς φάκελο)");
const isBar=n=>n.attrs?.personal_toolbar_folder==="true";
const now=()=>String(Math.floor(Date.now()/1000));
const norm=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/ς/g,"σ");
const tagsOf=n=>(n.attrs.tags||"").split(",").map(t=>t.trim()).filter(Boolean);
function setTags(n,list){
  const seen=new Set(), out=[]; for(const t of list){const c=t.replace(/[,\s]+/g," ").trim(),k=norm(c);if(c&&!seen.has(k)){seen.add(k);out.push(c)}}
  if(out.length)n.attrs.tags=out.join(","); else delete n.attrs.tags;
}
const hasTag=(n,t)=>tagsOf(n).some(x=>norm(x)===norm(t));
function allTags(){const m=new Map();for(const b of bookmarks())for(const t of tagsOf(b.n)){const k=norm(t);const e=m.get(k)||{name:t,c:0};e.c++;m.set(k,e)}return [...m.values()].sort((a,b)=>b.c-a.c||a.name.localeCompare(b.name,LANG$))}
function key(url,l=loose){
  if(!l||!/^https?:/i.test(url))return url;
  try{const u=new URL(url);return u.host.replace(/^www\./,"")+u.pathname.replace(/\/+$/,"")+u.search+u.hash}catch(e){return url}
}
function dupGroups(){
  const m=new Map();
  for(const b of bookmarks()){const k=key(b.n.url);if(!m.has(k))m.set(k,[]);m.get(k).push(b)}
  return [...m.values()].filter(g=>g.length>1);
}

/* ---------- αλλαγές και αναίρεση ---------- */
const undoState=()=>{$("#undo").disabled=!undoStack.length};
function snapshot(){ undoStack.push({root:structuredClone(root),removed:removed.slice()}); if(undoStack.length>15)undoStack.shift(); undoState() }
function done(text){ meta.changes=(meta.changes||0)+1; save(); say(text); render() }
function undo(){
  const h=undoStack.pop(); if(!h)return;
  root=h.root; removed=h.removed; dupSel.clear(); linkSel.clear(); sel.clear(); undoState();
  if(view.type==="folder"&&!(root&&index().has(view.id)))view={type:"all"};
  done(T$("Η τελευταία αλλαγή αναιρέθηκε."));
}
function trash(n,path,reason){removed.push({id:nextId++,reason,path:path.slice(),node:n,at:Date.now()})}
function removeIds(ids,reason){
  snapshot(); let c=0;
  (function go(node,path){
    node.kids=node.kids.filter(k=>{
      if(isFolder(k)){go(k,path.concat(k.name));return true}
      if(ids.has(k.id)){trash(k,path,reason);c++;return false}
      return true;
    });
  })(root,[]);
  return c;
}
function detach(ids){ // βγάζει τα στοιχεία από τη θέση τους, με τη σειρά που έχουν
  const out=[];(function go(node){node.kids=node.kids.filter(k=>{if(ids.has(k.id)){out.push(k);return false}if(isFolder(k))go(k);return true})})(root);return out;
}
function moveTo(ids,targetId,beforeId){
  const m=index(), t=m.get(targetId); if(!t||!isFolder(t.n))return say(T$("Ο φάκελος δεν υπάρχει πια."));
  ids=new Set([...ids].filter(i=>m.has(i)&&i!==0)); if(!ids.size||ids.has(beforeId))return;
  for(const i of ids){const n=m.get(i).n;if(isFolder(n)){let bad=n===t.n;walk(n,[],k=>{if(k===t.n)bad=true});if(bad)return say(T$("Ένας φάκελος δεν μπαίνει μέσα στον εαυτό του."))}}
  snapshot(); const items=detach(ids);
  const at=beforeId?t.n.kids.findIndex(k=>k.id===beforeId):-1;
  t.n.kids.splice(at<0?t.n.kids.length:at,0,...items);
  sel.clear(); done((items.length===1?T$("Μετακινήθηκε"):T$("Μετακινήθηκαν ")+items.length)+T$(" στο «")+(targetId?t.n.name:T$("(χωρίς φάκελο)"))+T$("»."));
}
function shift(ids,dir){ // ένα βήμα πάνω ή κάτω, ανάμεσα σε όμοια στοιχεία
  const m=index(), first=m.get([...ids][0]); if(!first)return;
  const kids=first.parent.kids, kind=k=>isFolder(first.n)?isFolder(k):k.url!=null, line=kids.filter(kind);
  const order=line.slice(); const idx=order.map((k,i)=>ids.has(k.id)?i:-1).filter(i=>i>=0); if(dir>0)idx.reverse();
  let moved=false;
  for(const i of idx){const j=i+dir;if(j<0||j>=order.length||ids.has(order[j].id))continue;[order[i],order[j]]=[order[j],order[i]];moved=true}
  if(!moved)return say(T$("Είναι ήδη στην άκρη."));
  snapshot(); let i=0; for(let p=0;p<kids.length;p++)if(kind(kids[p]))kids[p]=order[i++];
  done(T$("Η σειρά άλλαξε."));
}

/* ---------- καρτέλες ---------- */
const TABS=[["lib",T$("Βιβλιοθήκη")],["dups",T$("Διπλότυπα")],["folders",T$("Φάκελοι")],["links",T$("Νεκρά links")],["trash",T$("Κάδος")],["file",T$("Αρχείο και αντίγραφα")],["guide",T$("Οδηγίες")]];
function go(t){tab=t;page=0;query="";limit=200;say("");render();scrollTo(0,0)}
function render(){
  $("#nav").replaceChildren(...TABS.map(([id,name])=>{const b=btn(id==="trash"&&removed.length?name+" ("+removed.length+")":name,()=>go(id));b.disabled=!root&&!["lib","guide","file"].includes(id);if(id===tab)b.setAttribute("aria-current","page");return b}));
  $("#add").disabled=false;
  if(!root&&!["guide","file"].includes(tab))tab="lib";
  $("#main").replaceChildren(...[].concat(VIEWS[tab]()).filter(Boolean));
}
const card=(title,...kids)=>el("section",{className:"card"},el("h2",{},title),...kids);
const plural=(n,one,many)=>n+" "+(n===1?one:many);

/* ---------- βιβλιοθήκη ---------- */
const canOpen=u=>/^(https?|ftp|mailto):/i.test(u);
const hostOf=u=>{try{return new URL(u).host.replace(/^www\./,"")||u}catch(e){return u}};
function viewItems(){
  const all=bookmarks(), q=norm(query).split(/\s+/).filter(Boolean); let list;
  if(q.length)list=all.filter(b=>{const h=norm([b.n.title,b.n.url,b.n.attrs.tags,b.n.desc,b.path.join(" ")].join(" "));return q.every(w=>h.includes(w))});
  else if(view.type==="folder")list=all.filter(b=>b.parent.id===view.id);
  else if(view.type==="tag")list=all.filter(b=>hasTag(b.n,view.tag));
  else if(view.type==="star")list=all.filter(b=>hasTag(b.n,STAR));
  else if(view.type==="untagged")list=all.filter(b=>!tagsOf(b.n).length);
  else if(view.type==="loose")list=all.filter(b=>b.parent===root);
  else list=all;
  const by={title:(a,b)=>a.n.title.localeCompare(b.n.title,LANG$),new:(a,b)=>(+b.n.attrs.add_date||0)-(+a.n.attrs.add_date||0),old:(a,b)=>(+a.n.attrs.add_date||0)-(+b.n.attrs.add_date||0),site:(a,b)=>hostOf(a.n.url).localeCompare(hostOf(b.n.url))};
  return by[sort]?list.sort(by[sort]):list;
}
function viewName(){
  if(query.trim())return T$("Αναζήτηση σε όλη τη βιβλιοθήκη");
  if(view.type==="folder")return index().get(view.id).n.name||T$("(χωρίς όνομα)");
  return {all:T$("Όλοι οι σελιδοδείκτες"),star:T$("★ Αγαπημένα"),untagged:T$("Χωρίς ετικέτα"),loose:T$("Χωρίς φάκελο"),tag:T$("Ετικέτα: ")+view.tag}[view.type];
}
function show(v){view=v;query="";limit=200;sel.clear();lastClick=null;if(v.type==="folder"){const m=index();let p=m.get(v.id)?.parent;while(p&&p.id){openIds.add(p.id);p=m.get(p.id)?.parent}}render()}
function dropZone(e,fn){
  e.ondragover=ev=>{if(ev.dataTransfer.types.includes("text/x-veagle")){ev.preventDefault();ev.stopPropagation();e.classList.add("over")}};
  e.ondragleave=()=>e.classList.remove("over");
  e.ondrop=ev=>{const d=ev.dataTransfer.getData("text/x-veagle");if(!d)return;ev.preventDefault();e.classList.remove("over");fn(new Set(JSON.parse(d)))};
}
const dragStart=(ev,ids)=>{ev.dataTransfer.setData("text/x-veagle",JSON.stringify([...ids]));ev.dataTransfer.effectAllowed="move"};
function sideLink(name,count,on,fn){return el("div",{className:"node"},el("button",{type:"button",className:"go",onclick:fn,"aria-current":on?"true":null},el("span",{},name),el("span",{className:"c"},String(count))))}
function treeOf(node){
  return el("ul",{},node.kids.filter(isFolder).map(f=>{
    const subs=f.kids.some(isFolder), open=openIds.has(f.id);
    const g=el("button",{type:"button",className:"go",title:f.name,draggable:true,onclick:()=>show({type:"folder",id:f.id}),ondragstart:ev=>dragStart(ev,[f.id]),"aria-current":view.type==="folder"&&view.id===f.id&&!query?"true":null},el("span",{},f.name||T$("(χωρίς όνομα)")),el("span",{className:"c"},String(countIn(f))));
    dropZone(g,ids=>moveTo(ids,f.id));
    return el("li",{},el("div",{className:"node"},subs?el("button",{type:"button",className:"tw","aria-expanded":String(open),"aria-label":(open?T$("Κλείσε "):T$("Άνοιξε "))+f.name,"data-tw":f.id,onclick:()=>{open?openIds.delete(f.id):openIds.add(f.id);drawSide();$('[data-tw="'+f.id+'"]')?.focus()}},open?"▾":"▸"):el("span",{className:"tw"}),g),subs&&open?treeOf(f):null);
  }));
}
let sideOpen=innerWidth>820;
function drawSide(){
  const s=$("#side"), y=s.scrollTop, all=bookmarks(), tags=allTags().filter(t=>norm(t.name)!==norm(STAR)), is=t=>view.type===t&&!query;
  const looseN=all.filter(b=>b.parent===root).length;
  s.replaceChildren(el("summary",{},T$("Φάκελοι και ετικέτες")),
    sideLink(T$("Όλοι"),all.length,is("all"),()=>show({type:"all"})),
    sideLink(T$("★ Αγαπημένα"),all.filter(b=>hasTag(b.n,STAR)).length,is("star"),()=>show({type:"star"})),
    sideLink(T$("Χωρίς ετικέτα"),all.filter(b=>!tagsOf(b.n).length).length,is("untagged"),()=>show({type:"untagged"})),
    looseN?sideLink(T$("Χωρίς φάκελο"),looseN,is("loose"),()=>show({type:"loose"})):"",
    el("h3",{},T$("Φάκελοι")),treeOf(root),el("div",{className:"row"},btn(T$("+ Νέος φάκελος"),()=>newFolder(0),"tag")),
    tags.length?el("h3",{},T$("Ετικέτες")):"",
    el("div",{className:"tags"},tags.slice(0,60).map(t=>el("button",{type:"button",className:"tag","aria-pressed":String(is("tag")&&norm(view.tag)===norm(t.name)),onclick:()=>show({type:"tag",tag:t.name})},t.name+" "+t.c))));
  s.scrollTop=y;
}
function rowOf(b,list,i){
  const n=b.n, ordered=view.type==="folder"&&!query.trim()&&sort==="manual", icon=n.attrs.icon||"";
  const box=el("input",{type:"checkbox",checked:sel.has(n.id),"aria-label":T$("Επιλογή: ")+(n.title||n.url),onclick:ev=>{
    const on=box.checked, a=ev.shiftKey&&lastClick!=null?list.findIndex(x=>x.n.id===lastClick):-1;
    for(const x of a<0?[b]:list.slice(Math.min(a,i),Math.max(a,i)+1))on?sel.add(x.n.id):sel.delete(x.n.id);
    lastClick=n.id; drawList(); $('[data-box="'+n.id+'"]')?.focus();
  },"data-box":n.id});
  const starred=hasTag(n,STAR);
  const r=el("div",{className:"bm"+(sel.has(n.id)?" sel":""),draggable:true,ondragstart:ev=>dragStart(ev,sel.has(n.id)?sel:[n.id])},box,
    icon.startsWith("data:image/")?el("img",{className:"ic",src:icon,alt:"",loading:"lazy"}):el("span",{className:"ic","aria-hidden":"true"},(hostOf(n.url)[0]||"?").toUpperCase()),
    el("div",{},canOpen(n.url)?el("a",{className:"t",href:n.url,target:"_blank",rel:"noopener noreferrer",draggable:false},n.title||n.url):el("span",{className:"t"},n.title||n.url),
      el("div",{className:"u"},(canOpen(n.url)?hostOf(n.url):short(n.url)+T$(" (δεν ανοίγει από εδώ)"))+(ordered?"":" · "+pathText(b.path))),
      n.desc?el("div",{className:"note"},n.desc):null,
      tagsOf(n).some(t=>norm(t)!==norm(STAR))?el("div",{className:"tags"},tagsOf(n).filter(t=>norm(t)!==norm(STAR)).map(t=>btn(t,()=>show({type:"tag",tag:t}),"tag"))):null),
    el("div",{},el("button",{type:"button",className:"icon","aria-pressed":String(starred),"aria-label":(starred?T$("Βγάλε από τα αγαπημένα: "):T$("Βάλε στα αγαπημένα: "))+(n.title||n.url),title:T$("Αγαπημένο"),onclick:()=>{
        snapshot();const x=index().get(n.id).n;setTags(x,starred?tagsOf(x).filter(t=>norm(t)!==norm(STAR)):[...tagsOf(x),STAR]);done(starred?T$("Βγήκε από τα αγαπημένα."):T$("Μπήκε στα αγαπημένα."))}},starred?"★":"☆"),
      el("button",{type:"button",className:"icon","aria-label":T$("Επεξεργασία: ")+(n.title||n.url),title:T$("Επεξεργασία"),onclick:()=>edit(n.id)},"✎")));
  if(ordered)dropZone(r,ids=>{const x=index().get(n.id);if(x)moveTo(ids,x.parent.id,n.id)});
  return r;
}
function drawList(){
  const list=viewItems(), inFolder=view.type==="folder"&&!query.trim(), f=inFolder?index().get(view.id):null, box=$("#list"), out=[];
  out.push(el("div",{className:"head"},el("h2",{},viewName()+" ",el("span",{className:"mute small"},"("+list.length+")")),
    f?[btn(T$("+ Υποφάκελος"),()=>newFolder(view.id)),btn(T$("Μετονομασία"),()=>rename(view.id)),btn(T$("Μετακίνηση"),()=>moveDialog(new Set([view.id]))),btn(T$("Συγχώνευση"),()=>merge(view.id)),
      el("button",{type:"button","aria-label":T$("Ο φάκελος πιο πάνω"),onclick:()=>shift(new Set([view.id]),-1)},"↑"),el("button",{type:"button","aria-label":T$("Ο φάκελος πιο κάτω"),onclick:()=>shift(new Set([view.id]),1)},"↓"),btn(T$("Διαγραφή"),()=>delFolder(view.id),"danger")]:null));
  if(f&&f.path.length)out.push(el("div",{className:"u"},T$("Μέσα στο: ")+pathText(f.path)));
  if(f&&f.n.kids.some(isFolder))out.push(el("div",{className:"subs"},f.n.kids.filter(isFolder).map(k=>{const b=btn("📁 "+(k.name||T$("(χωρίς όνομα)"))+" ("+countIn(k)+")",()=>show({type:"folder",id:k.id}));dropZone(b,ids=>moveTo(ids,k.id));return b})));
  if(sel.size)out.push(el("div",{className:"row bulk"},el("b",{},plural(sel.size,T$("επιλεγμένος"),T$("επιλεγμένοι"))),
    btn(T$("Μετακίνηση"),()=>moveDialog(new Set(sel))),btn(T$("Ετικέτες"),()=>tagDialog()),
    inFolder&&sort==="manual"?[el("button",{type:"button","aria-label":T$("Πιο πάνω"),onclick:()=>shift(new Set(sel),-1)},"↑"),el("button",{type:"button","aria-label":T$("Πιο κάτω"),onclick:()=>shift(new Set(sel),1)},"↓")]:null,
    btn(T$("Στον κάδο"),()=>binSelected(),"danger"),btn(T$("Ακύρωση επιλογής"),()=>{sel.clear();drawList()})));
  if(list.length){
    const allOn=list.every(b=>sel.has(b.n.id));
    out.push(el("label",{className:"opt small"},el("input",{type:"checkbox",checked:allOn,onchange:()=>{for(const b of list)allOn?sel.delete(b.n.id):sel.add(b.n.id);drawList()}}),T$("Επιλογή όλων (")+list.length+")"));
    out.push(...list.slice(0,limit).map((b,i)=>rowOf(b,list,i)));
    if(list.length>limit)out.push(el("div",{className:"row"},btn(T$("Δείξε περισσότερους (")+(list.length-limit)+T$(" ακόμα)"),()=>{limit+=200;drawList()})));
  }else out.push(el("p",{className:"mute"},query.trim()?T$("Δεν βρέθηκε κάτι. Δοκίμασε λιγότερα γράμματα."):view.type==="folder"?T$("Δεν υπάρχει σελιδοδείκτης κατευθείαν σε αυτόν τον φάκελο."):view.type==="star"?T$("Πάτησε το ☆ δίπλα σε έναν σελιδοδείκτη για να τον βάλεις εδώ."):T$("Δεν υπάρχει κάτι εδώ ακόμα. Πάτησε «+ Νέος σελιδοδείκτης».")));
  box.replaceChildren(...out);
}
function binSelected(){if(!sel.size)return;const c=removeIds(sel,T$("διαγραφή"));sel.clear();done((c===1?T$("Ο σελιδοδείκτης πήγε"):c+T$(" σελιδοδείκτες πήγαν"))+T$(" στον Κάδο. Μπορείς να πατήσεις Αναίρεση."))}
function folderSelect(chosen,banned){
  return el("select",{},el("option",{value:"0",selected:!chosen},T$("(χωρίς φάκελο)")),folders().filter(f=>!banned||!banned.has(f.n.id)).map(f=>el("option",{value:String(f.n.id),selected:f.n.id===chosen,"data-path":pathText(f.path)},"\u00a0\u00a0".repeat(f.path.length-1)+(f.n.name||T$("(χωρίς όνομα)")))));
}
/* λίστα φακέλων με πεδίο: γράφεις λίγα γράμματα και μένουν όσοι ταιριάζουν */
function folderField(label,s,first){
  const all=[...s.options], out=el("span",{className:"small mute",role:"status"});
  const q=el("input",{type:"text",autocomplete:"off",placeholder:T$("Γράψε λίγα γράμματα για να βρεις φάκελο"),"aria-label":label+T$(": αναζήτηση"),oninput:()=>{
    const w=norm(q.value).split(/\s+/).filter(Boolean), was=s.value;
    const hit=w.length?all.filter(o=>{const p=norm(o.dataset.path||o.textContent);return w.every(x=>p.includes(x))}):all;
    s.replaceChildren(...hit.map(o=>{o.dataset.label??=o.textContent;o.textContent=w.length?o.dataset.path||o.dataset.label:o.dataset.label;return o}));
    s.size=w.length?Math.min(8,Math.max(2,hit.length)):1; s.style.height=w.length?"auto":"";
    if(hit.length)s.value=hit.some(o=>o.value===was)?was:hit[0].value;
    out.textContent=w.length?(hit.length?plural(hit.length,T$("φάκελος ταιριάζει"),T$("φάκελοι ταιριάζουν")):T$("Δεν βρέθηκε φάκελος")):"";
  }});
  if(first)q.setAttribute("data-first",""); s.setAttribute("aria-label",label);
  return el("div",{className:"field"},el("span",{},label),q,el("div",{style:"height:6px"}),s,out);
}
const noFolder=s=>s.value===""?T$("Διάλεξε έναν φάκελο."):"";
const field=(label,input)=>el("label",{className:"field"},el("span",{},label),input);
function banOf(ids){const b=new Set(),m=index();for(const i of ids){const x=m.get(i)?.n;if(x&&isFolder(x)){b.add(i);walk(x,[],k=>b.add(k.id))}}return b}
async function moveDialog(ids){
  const s=folderSelect(view.type==="folder"&&!ids.has(view.id)?view.id:0,banOf(ids));
  if(await ask(T$("Πού να μετακινηθεί;"),folderField(T$("Φάκελος"),s,true),{ok:T$("Μετακίνηση"),check:()=>noFolder(s)}))moveTo(ids,Number(s.value));
}
function tagPicker(input){
  const top=allTags().filter(t=>norm(t.name)!==norm(STAR)).slice(0,14);
  return top.length?el("div",{className:"tags",style:"margin:-6px 0 12px"},top.map(t=>btn("+ "+t.name,()=>{const cur=input.value.split(",").map(x=>x.trim()).filter(Boolean);if(!cur.some(x=>norm(x)===norm(t.name)))cur.push(t.name);input.value=cur.join(", ")},"tag"))):"";
}
async function tagDialog(){
  const ids=new Set(sel), add=el("input",{type:"text","data-first":"",placeholder:T$("π.χ. δουλειά, συνταγές")}), rem=el("input",{type:"text"});
  if(!await ask(T$("Ετικέτες για ")+plural(ids.size,T$("σελιδοδείκτη"),T$("σελιδοδείκτες")),[field(T$("Πρόσθεσε (χώρισέ τες με κόμμα)"),add),tagPicker(add),field(T$("Αφαίρεσε (χώρισέ τες με κόμμα)"),rem)],{ok:T$("Αποθήκευση"),check:()=>add.value.trim()||rem.value.trim()?"":T$("Γράψε μια ετικέτα.")}))return;
  const out=new Set(rem.value.split(",").map(norm).map(x=>x.trim()).filter(Boolean)), m=index();
  snapshot(); for(const i of ids){const n=m.get(i)?.n;if(n)setTags(n,[...tagsOf(n),...add.value.split(",")].filter(t=>!out.has(norm(t).trim())))}
  done(T$("Οι ετικέτες άλλαξαν."));
}
function fixUrl(v){
  v=v.trim(); if(!v)return "";
  const bare=!/^[a-z][a-z0-9+.-]*:/i.test(v)||/^[^/:]+\.[^/:]+:\d+/.test(v)||/^localhost:/i.test(v); if(bare)v="https://"+v;
  try{const u=new URL(v);if(!/^https?:$/.test(u.protocol))return v;
    if(!u.hostname||/%|\s/.test(u.hostname)||(bare&&!/\.|^localhost$/.test(u.hostname)))return "";return v}catch(e){return ""}
}
async function edit(id,pre){
  if(!root){root={id:0,name:"",attrs:{},kids:[]}}
  const cur=id?index().get(id):null; if(id&&!cur)return say(T$("Ο σελιδοδείκτης δεν υπάρχει πια."));
  const n=cur?.n, url=el("input",{type:"text",inputMode:"url",autocomplete:"off",spellcheck:false,placeholder:"https://…",value:n?n.url:pre?.url||""}), title=el("input",{type:"text",value:n?n.title:pre?.title||""}),
    tags=el("input",{type:"text",value:n?tagsOf(n).filter(t=>norm(t)!==norm(STAR)).join(", "):"",placeholder:T$("π.χ. δουλειά, συνταγές")}), note=el("textarea",{rows:3,value:n?.desc||""}),
    fol=folderSelect(n?cur.parent.id:view.type==="folder"?view.id:0), dup=el("p",{className:"small mute",role:"status"});
  const checkDup=()=>{const u=fixUrl(url.value),k=u&&key(u,true),hit=k&&bookmarks().filter(b=>b.n.id!==id&&key(b.n.url,true)===k);dup.textContent=hit&&hit.length?T$("Υπάρχει ήδη στο: ")+hit.slice(0,3).map(b=>pathText(b.path)).join(", ")+T$(". Μπορείς να τον βάλεις ξανά αν θέλεις."):""};
  url.oninput=checkDup; checkDup(); (n||pre?title:url).setAttribute("data-first","");
  const ok=await ask(n?T$("Επεξεργασία σελιδοδείκτη"):T$("Νέος σελιδοδείκτης"),[field(T$("Διεύθυνση"),url),dup,field(T$("Τίτλος"),title),folderField(T$("Φάκελος"),fol),field(T$("Ετικέτες (χώρισέ τες με κόμμα)"),tags),tagPicker(tags),field(T$("Σημείωση"),note)],
    {ok:T$("Αποθήκευση"),check:()=>(n&&url.value===n.url)||fixUrl(url.value)?noFolder(fol):T$("Η διεύθυνση δεν είναι σωστή. Γράψε κάτι σαν www.ferelis.gr")});
  if(!ok){render();return}
  const m=index(), target=(m.get(Number(fol.value))||m.get(0)).n, x=id?m.get(id):null; if(id&&!x)return say(T$("Ο σελιδοδείκτης δεν υπάρχει πια."));
  snapshot();
  const b=x?x.n:{id:nextId++,title:"",url:"",attrs:{add_date:now()}}, u=n&&url.value===n.url?n.url:fixUrl(url.value), star=x&&hasTag(b,STAR);
  if(x&&hostOf(u)!==hostOf(b.url)){delete b.attrs.icon;delete b.attrs.icon_uri}
  b.url=u; b.title=title.value.trim()||hostOf(u); if(note.value.trim())b.desc=note.value.trim(); else delete b.desc;
  setTags(b,[...tags.value.split(","),...(star?[STAR]:[])]);
  if(!x)target.kids.push(b); else if(x.parent!==target){x.parent.kids.splice(x.parent.kids.indexOf(b),1);target.kids.push(b)}
  if(!x&&tab!=="lib")tab="lib";
  done(x?T$("Αποθηκεύτηκε."):T$("Ο σελιδοδείκτης μπήκε στο «")+(target.id?target.name:T$("(χωρίς φάκελο)"))+T$("»."));
}
async function newFolder(parentId){
  const name=el("input",{type:"text","data-first":""}), s=folderSelect(parentId);
  if(!await ask(T$("Νέος φάκελος"),[field(T$("Όνομα"),name),folderField(T$("Μέσα στον φάκελο"),s)],{ok:T$("Δημιουργία"),check:()=>name.value.trim()?noFolder(s):T$("Γράψε ένα όνομα.")}))return;
  const p=index().get(Number(s.value)); if(!p)return say(T$("Ο φάκελος δεν υπάρχει πια."));
  snapshot(); const f={id:nextId++,name:name.value.trim(),attrs:{add_date:now(),last_modified:now()},kids:[]}; p.n.kids.push(f); if(p.n.id)openIds.add(p.n.id);
  done(T$("Ο φάκελος «")+f.name+T$("» δημιουργήθηκε."));
}

const VIEWS={
guide(){return guideView()},
lib(){
  if(!root)return welcome();
  const search=el("input",{id:"q",type:"search",placeholder:T$("Αναζήτηση σε τίτλο, διεύθυνση, ετικέτες, σημειώσεις"),value:query,"aria-label":T$("Αναζήτηση"),oninput:e=>{query=e.target.value;limit=200;sel.clear();drawList();drawSide()}});
  const s=el("select",{"aria-label":T$("Ταξινόμηση"),onchange:e=>{sort=e.target.value;drawList()}},[["manual",T$("Δική μου σειρά")],["title",T$("Αλφαβητικά")],["new",T$("Νεότεροι πρώτα")],["old",T$("Παλιότεροι πρώτα")],["site",T$("Ανά ιστότοπο")]].map(([v,t])=>el("option",{value:v,selected:sort===v},t)));
  const side=el("details",{id:"side",className:"card side",open:sideOpen,ontoggle:()=>{sideOpen=side.open}});
  queueMicrotask(()=>{if($("#side")===side){drawSide();drawList()}});
  return el("div",{className:"lib"},side,el("div",{},el("div",{className:"bar"},search,s),el("section",{className:"card",id:"list"})));
},
file(){
  const ok=agreed.backup&&agreed.terms, out=[];
  if(root)out.push(card(T$("Κατέβασε τη βιβλιοθήκη σου"),
    el("div",{className:"stats"},stat(bookmarks().length,T$("σελιδοδείκτες")),stat(folders().length,T$("φάκελοι")),stat(allTags().length,T$("ετικέτες")),stat(meta.changes||0,T$("αλλαγές από το τελευταίο κατέβασμα"))),
    el("p",{},T$("Το αρχείο ανοίγει σε κάθε browser και είναι και το αντίγραφο ασφαλείας σου. ")+(meta.exported?T$("Τελευταίο κατέβασμα: ")+when(meta.exported)+".":T$("Δεν το έχεις κατεβάσει ακόμα."))),
    el("div",{className:"row"},btn(T$("Κατέβασε το αρχείο"),()=>{download("veagle-bookmarks-"+stamp()+".html",exportHtml(),"text/html");meta.changes=0;meta.exported=Date.now();save();render()},true),btn(T$("Πώς το βάζω στον browser μου;"),()=>go("guide"))),
    help("s5",false,STEP.save)));
  else out.push(card(T$("Δεν υπάρχει βιβλιοθήκη ακόμα"),el("p",{},T$("Φόρτωσε αρχείο από κάτω ή πάτησε «+ Νέος σελιδοδείκτης»."))));
  if(!ok)out.push(disclaimer());
  const input=el("input",{type:"file",accept:".html,.htm",disabled:!ok,onchange:async e=>{const f=e.target.files[0];e.target.value="";if(f)await importFile(f)}});
  out.push(card(root?T$("Πρόσθεσε ή αντικατάστησε από αρχείο"):T$("Φόρτωσε το αρχείο του browser σου"),help("s1",!root,STEP.file),
    ok?null:el("p",{},el("b",{},T$("Το κουμπί ανοίγει μόλις τσεκάρεις και τα δύο κουτάκια στο κόκκινο πλαίσιο."))),
    el("div",{className:"row"},el("label",{className:"filebtn"+(ok?"":" off")},T$("Διάλεξε αρχείο…"),input),btn(T$("Δεν ξέρω πώς βγάζω το αρχείο"),()=>go("guide"))),
    el("p",{className:"small mute"},T$("Το αρχικό σου αρχείο δεν αλλάζει ποτέ."))));
  if(ok)out.push(el("details",{className:"help"},el("summary",{},T$("Αντίγραφο ασφαλείας και αποποίηση ευθύνης (τα έχεις αποδεχτεί)")),disclaimer()));
  if(/^https?:$/.test(location.protocol)){
    const a=el("a",{className:"mark",onclick:e=>{e.preventDefault();say(T$("Μην το πατάς εδώ: σύρε το με το ποντίκι στη γραμμή σελιδοδεικτών."))}},T$("+ Στο Veagle"));
    a.setAttribute("href","javascript:(()=>{window.open("+JSON.stringify(location.origin+location.pathname+"#add=")+"+encodeURIComponent(location.href)+'&title='+encodeURIComponent(document.title),'_blank','noopener')})()");
    out.push(card(T$("Κουμπί για γρήγορη προσθήκη (προαιρετικό)"),el("p",{},T$("Σύρε το κουμπί στη γραμμή σελιδοδεικτών του browser σου. Μετά, όταν βλέπεις μια σελίδα που σου αρέσει, πάτησέ το: ανοίγει η βιβλιοθήκη με τη διεύθυνση έτοιμη και εσύ πατάς Αποθήκευση.")),el("p",{},a),
      el("p",{className:"small mute"},T$("Η διεύθυνση μένει στον υπολογιστή σου, δεν στέλνεται σε server. Σε λίγες σελίδες με αυστηρή ασφάλεια το κουμπί δεν δουλεύει."))));
  }
  out.push(card(T$("Πού βρίσκεται η βιβλιοθήκη μου;"),el("ul",{className:"ul"},[
    T$("Μέσα **σε αυτόν τον browser, σε αυτόν τον υπολογιστή**. Αποθηκεύεται μετά από κάθε αλλαγή που κάνεις και δεν ανεβαίνει πουθενά."),
    T$("Όποιος χρησιμοποιεί τον ίδιο λογαριασμό υπολογιστή και browser μπορεί να τη δει."),
    T$("**Χάνεται** αν καθαρίσεις τα δεδομένα ιστότοπων του browser ή αν δουλεύεις σε ανώνυμο παράθυρο. Το Safari μπορεί να τη σβήσει αν δεν ανοίξεις τη σελίδα για μέρες. Γι' αυτό κατέβαζε αντίγραφο."),
    T$("Οι σελιδοδείκτες του ίδιου του browser **δεν αλλάζουν μόνοι τους**. Για να περάσουν εκεί, κατεβάζεις το αρχείο και κάνεις εισαγωγή.")].map(li)),
    el("div",{className:"row"},navigator.storage?.persist?btn(T$("Ζήτα από τον browser να μην τη σβήσει μόνος του"),async()=>say(await navigator.storage.persist()?T$("Ο browser δέχτηκε να κρατά τη βιβλιοθήκη."):T$("Ο browser δεν το δέχτηκε. Κατέβαζε αντίγραφο τακτικά."))):null,
      root?btn(T$("Σβήσε τη βιβλιοθήκη από αυτόν τον browser"),wipe,"danger"):null)));
  return out;
},
dups(){
  const groups=dupGroups();
  const pref=el("select",{"aria-label":T$("Φάκελος που προτιμάς"),onchange:e=>{prefer=e.target.value}},el("option",{value:""},T$("Δεν έχω προτίμηση (κράτα το πρώτο)")),
    folders().filter(f=>f.path.length<=2).map(f=>el("option",{value:String(f.n.id),selected:prefer===String(f.n.id)},pathText(f.path)+" ("+countIn(f.n)+")")));
  const suggest=()=>{
    const f=folders().find(x=>String(x.n.id)===prefer);
    const inside=new Set(); if(f)walk(f.n,[],n=>inside.add(n.id));
    dupSel.clear();
    for(const g of groups){const keep=g.find(b=>inside.has(b.n.id))||g[0];for(const b of g)if(b!==keep)dupSel.add(b.n.id)}
    say(T$("Τσεκάρισα ")+dupSel.size+T$(" αντίγραφα. Δεν σβήστηκε ακόμα τίποτα, έλεγξέ τα πρώτα.")); render();
  };
  const q=norm(query);
  const shown=groups.filter(g=>!q||g.some(b=>norm(b.n.title+" "+b.n.url+" "+pathText(b.path)).includes(q)));
  const del=btn(T$("Στον κάδο τα τσεκαρισμένα (")+dupSel.size+")",async()=>{
    const full=groups.filter(g=>g.every(b=>dupSel.has(b.n.id))).length;
    if(!await ask(T$("Στον Κάδο: ")+plural(dupSel.size,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+"."+(full?T$(" Προσοχή: σε ")+plural(full,T$("διεύθυνση"),T$("διευθύνσεις"))+T$(" έχεις τσεκάρει ΟΛΑ τα αντίγραφα."):T$(" Από κάθε διεύθυνση μένει τουλάχιστον ένα αντίγραφο."))+T$(" Μπορείς να το αναιρέσεις.")))return;
    const n=removeIds(dupSel,T$("διπλότυπο")); dupSel.clear(); done(T$("Στον Κάδο: ")+plural(n,T$("αντίγραφο"),T$("αντίγραφα"))+".");
  },true);
  del.disabled=!dupSel.size;
  return [card(T$("Διπλότυπα"),
    help("s2",false,STEP.dups),
    el("p",{},T$("Βρήκα ")+plural(groups.length,T$("διεύθυνση που υπάρχει"),T$("διευθύνσεις που υπάρχουν"))+T$(" πάνω από μία φορά. Όποιο τσεκάρεις πάει στον Κάδο, τα άλλα μένουν.")),
    el("label",{className:"copy"},el("input",{type:"checkbox",checked:loose,onchange:e=>{loose=e.target.checked;dupSel.clear();page=0;render()}}),
      el("span",{},T$("Θεώρησε ίδια και όσα διαφέρουν μόνο σε http/https, www ή τελική κάθετο /. Συνήθως είναι η ίδια σελίδα, όχι όμως πάντα."))),
    el("p",{},T$("Θέλεις να σου προτείνω; Διάλεξε από ποιον φάκελο προτιμάς να κρατηθούν τα αντίγραφα:")),
    el("div",{className:"row"},pref,btn(T$("Πρότεινε τι να σβηστεί"),suggest),btn(T$("Ξετσεκάρισμα όλων"),()=>{dupSel.clear();render()})),
    el("div",{className:"row"},del)),
    card(T$("Λίστα"),...pagedList(shown,g=>el("div",{className:"group"},
      el("div",{className:"t"},g[0].n.title||T$("(χωρίς τίτλο)")),el("div",{className:"u"},short(g[0].n.url)),
      g.map(b=>check(dupSel,b,loose?short(b.n.url):"")))))];
},
folders(){
  const all=folders();
  const empty=all.filter(f=>!countIn(f.n)&&!isBar(f.n));
  const names=new Map(); for(const f of all){const k=norm(f.n.name.trim());names.set(k,(names.get(k)||0)+1)}
  const q=norm(query);
  const shown=all.filter(f=>!q||norm(pathText(f.path)).includes(q)||(q===norm(T$("ιδια"))&&names.get(norm(f.n.name.trim()))>1));
  const drop=btn(T$("Σβήσε τους άδειους φακέλους (")+empty.length+")",async()=>{
    if(!await ask(T$("Άδειοι φάκελοι που θα σβηστούν: ")+empty.length+T$(". Δεν περιέχουν κανέναν σελιδοδείκτη.")))return;
    snapshot(); (function rec(n){n.kids=n.kids.filter(k=>{if(!isFolder(k))return true;rec(k);return countIn(k)>0||isBar(k)||k.kids.some(isFolder)})})(root);
    if(view.type==="folder"&&!index().has(view.id))view={type:"all"};
    done(T$("Οι άδειοι φάκελοι σβήστηκαν."));
  }); drop.disabled=!empty.length;
  return [card(T$("Τακτοποίηση φακέλων"),
    help("s3",false,STEP.folders),
    el("p",{},T$("«Συγχώνευση» μεταφέρει όλο το περιεχόμενο σε άλλο φάκελο. «Διαγραφή» σβήνει τον φάκελο και στέλνει στον Κάδο όσα έχει μέσα.")),
    el("p",{className:"small mute"},T$("Γράψε «ίδια» στην αναζήτηση για να δεις φακέλους με το ίδιο όνομα. Μετά από συγχώνευση, ξαναδές τα Διπλότυπα.")),
    el("div",{className:"row"},drop)),
    card(T$("Λίστα"),...pagedList(shown,f=>el("div",{className:"folder"},
      el("span",{className:"n"},pathText(f.path)+" ",el("span",{className:"mute"},"("+countIn(f.n)+")")),
      btn(T$("Άνοιγμα"),()=>{tab="lib";show({type:"folder",id:f.n.id})}),btn(T$("Μετονομασία"),()=>rename(f.n.id)),btn(T$("Συγχώνευση"),()=>merge(f.n.id)),btn(T$("Διαγραφή"),()=>delFolder(f.n.id),"danger"))))];
},
links(){
  const input=el("input",{type:"file",accept:".json",onchange:async e=>{
    const f=e.target.files[0]; if(!f)return;
    try{const d=JSON.parse((await f.text()).replace(/^\ufeff/,""));
      if(!Array.isArray(d.results))throw 0;
      links=new Map(d.results.map(r=>[r.url,r])); linkSel.clear(); say(T$("Φορτώθηκαν αποτελέσματα για ")+links.size+T$(" διευθύνσεις.")); render();
    }catch(err){say(T$("Αυτό δεν είναι αρχείο αποτελεσμάτων. Διάλεξε το link-results.json."))}
  }});
  const out=[card(T$("Νεκρά links (προαιρετικό)"),
    help("s4",!links,STEP.links),
    el("label",{className:"filebtn"},T$("Φόρτωσε αποτελέσματα…"),input))];
  if(links){
    const all=bookmarks(), hit=s=>all.filter(b=>links.get(b.n.url)?.status===s);
    const dead=hit("dead"), unsure=hit("unsure");
    const del=btn(T$("Στον κάδο τα τσεκαρισμένα (")+linkSel.size+")",async()=>{
      if(!await ask(T$("Στον Κάδο: ")+plural(linkSel.size,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+T$(". Μπορείς να το αναιρέσεις.")))return;
      const n=removeIds(linkSel,T$("link που δεν ανοίγει")); linkSel.clear(); done(T$("Στον Κάδο: ")+n+".");
    },true); del.disabled=!linkSel.size;
    const q=norm(query);
    const shown=dead.concat(unsure).filter(b=>!q||norm(b.n.title+" "+b.n.url).includes(q));
    out.push(card(T$("Αποτελέσματα"),
      el("div",{className:"stats"},stat(hit("ok").length,T$("ανοίγουν")),stat(dead.length,T$("δεν ανοίγουν")),stat(unsure.length,T$("αβέβαια"))),
      el("p",{},T$("«Αβέβαιο» σημαίνει ότι ο ιστότοπος αρνήθηκε ή άργησε. Συχνά δουλεύει κανονικά, γι' αυτό άνοιξέ το πριν το σβήσεις.")),
      el("div",{className:"row"},btn(T$("Τσέκαρε όσα δεν ανοίγουν"),()=>{for(const b of dead)linkSel.add(b.n.id);render()}),btn(T$("Ξετσεκάρισμα όλων"),()=>{linkSel.clear();render()}),del)),
      card(T$("Λίστα"),...pagedList(shown,b=>{const r=links.get(b.n.url);return el("div",{className:"group"},
        el("div",{className:"t"},(r.status==="dead"?"✖ ":"? ")+(b.n.title||T$("(χωρίς τίτλο)"))),
        /^https?:/i.test(b.n.url)?el("a",{className:"u",href:b.n.url,target:"_blank",rel:"noopener noreferrer"},short(b.n.url)):el("div",{className:"u"},short(b.n.url)),
        el("div",{className:"small mute"},String(r.reason||"")),check(linkSel,b,""))})));
  }
  return out;
},
trash(){
  const q=norm(query), shown=removed.slice().reverse().filter(r=>!q||norm(r.node.title+" "+r.node.url+" "+r.path.join(" ")).includes(q));
  const all=btn(T$("Επαναφορά όλων"),()=>restore(removed.map(r=>r.id)),true), empty=btn(T$("Άδειασμα κάδου"),async()=>{
    if(!await ask(T$("Οριστική διαγραφή από τον Κάδο: ")+plural(removed.length,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+T$(".\nΜετά το κλείσιμο της σελίδας δεν γίνεται αναίρεση."),null,{ok:T$("Άδειασμα")}))return;
    snapshot(); removed=[]; done(T$("Ο Κάδος άδειασε."))},"danger"), list=btn(T$("Κατέβασε λίστα"),()=>download("kados-"+stamp()+".txt","\ufeff"+removed.map(r=>[r.reason,pathText(r.path),r.node.title,r.node.url].join("\t")).join("\r\n")+T$("\r\nΔημιουργήθηκε με Veagle Bookmark Manager · ferelis.gr\r\n"),"text/plain"));
  all.disabled=empty.disabled=list.disabled=!removed.length;
  return card(T$("Κάδος"),el("p",{},T$("Ό,τι σβήνεις έρχεται εδώ και μένει μέχρι να αδειάσεις εσύ τον Κάδο. Η επαναφορά το γυρίζει στον φάκελό του.")),el("div",{className:"row"},all,list,empty),
    ...pagedList(shown,r=>el("div",{className:"folder"},el("div",{className:"n"},el("div",{},el("b",{},r.node.title||T$("(χωρίς τίτλο)"))),el("div",{className:"u"},short(r.node.url)),el("div",{className:"u"},pathText(r.path)+" · "+r.reason+" · "+when(r.at))),btn(T$("Επαναφορά"),()=>restore([r.id])))));
}
};
function restore(ids){
  const want=new Set(ids), back=removed.filter(r=>want.has(r.id)); if(!back.length)return;
  snapshot();
  for(const r of back){let f=root;for(const name of r.path){let k=f.kids.find(x=>isFolder(x)&&x.name===name);if(!k){k={id:nextId++,name,attrs:{add_date:now()},kids:[]};f.kids.push(k)}f=k}f.kids.push(structuredClone(r.node))}
  removed=removed.filter(r=>!want.has(r.id)); done(back.length===1?T$("Ο σελιδοδείκτης γύρισε στο «")+pathText(back[0].path)+T$("»."):T$("Γύρισαν ")+back.length+T$(" σελιδοδείκτες."));
}
function welcome(){
  return [card(T$("Όλοι οι σελιδοδείκτες σου σε ένα μέρος"),
    el("p",{},T$("Οργάνωσέ τους σε φακέλους, βάλε ετικέτες και σημειώσεις, βρες αμέσως ό,τι ψάχνεις και καθάρισε διπλότυπα και νεκρά links. Όλα μένουν σε αυτόν τον browser.")),
    el("div",{className:"row"},btn(T$("Φέρε τους σελιδοδείκτες μου"),()=>go("file"),true),btn(T$("Ξεκίνα με άδεια βιβλιοθήκη"),()=>{root={id:0,name:"",attrs:{},kids:[]};save();say(T$("Η βιβλιοθήκη σου είναι έτοιμη."));render()}),btn(T$("Οδηγίες"),()=>go("guide"))))];
}
async function importFile(f){
  const t=parse(await f.text()); let count=0; walk(t,[],n=>{if(n.url!=null)count++});
  if(!count)return say(T$("Δεν βρήκα σελιδοδείκτες. Διάλεξε το αρχείο HTML που έβγαλες από τον browser."));
  if(root&&bookmarks().length){
    const add=el("input",{type:"radio",name:"how",checked:true}), rep=el("input",{type:"radio",name:"how"}), skip=el("input",{type:"checkbox",checked:true});
    if(!await ask(T$("Το αρχείο «")+f.name+T$("» έχει ")+plural(count,T$("σελιδοδείκτη"),T$("σελιδοδείκτες"))+T$(". Τι να κάνω;"),[
      el("label",{className:"opt"},add,T$("Πρόσθεσέ τους σε νέο φάκελο, δίπλα σε όσους έχω")),
      el("label",{className:"opt",style:"margin-left:28px"},skip,T$("Μην προσθέσεις διευθύνσεις που έχω ήδη")),
      el("label",{className:"opt"},rep,T$("Αντικατάστησε τη βιβλιοθήκη μου με το αρχείο"))],{ok:T$("Συνέχισε")}))return;
    if(rep.checked){
      if(!await ask(T$("Η βιβλιοθήκη που έχεις τώρα (")+plural(bookmarks().length,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+T$(") θα αντικατασταθεί από το αρχείο (")+count+T$(").\nΑναιρείται μόνο μέχρι να κλείσεις τη σελίδα."),null,{ok:T$("Αντικατάσταση")}))return;
      snapshot(); root=t; view={type:"all"};
    }else{
      const have=new Set(bookmarks().map(b=>b.n.url)); let skipped=0;
      (function rec(n){delete n.attrs.personal_toolbar_folder;n.kids=n.kids.filter(k=>{if(isFolder(k)){const was=countIn(k);rec(k);return !was||countIn(k)>0}if(skip.checked&&k.url!=null&&have.has(k.url)){skipped++;return false}return true})})(t);
      if(skipped===count)return say(T$("Τους έχεις ήδη όλους. Δεν προστέθηκε τίποτα."));
      snapshot(); const box={id:nextId++,name:T$("Εισαγωγή ")+new Date().toLocaleDateString(LOC$()),attrs:{add_date:now()},kids:t.kids}; root.kids.push(box); view={type:"folder",id:box.id}; openIds.add(box.id);
      tab="lib"; return done(T$("Προστέθηκαν ")+(count-skipped)+"."+(skipped?T$(" Παραλείφθηκαν ")+skipped+T$(" που είχες ήδη."):""));
    }
  }else{const had=!!root;if(had)snapshot();root=t;view={type:"all"};if(!had){undoStack=[];undoState()}}
  sel.clear();dupSel.clear();linkSel.clear();links=null;sort="manual";query="";tab="lib";
  for(const k of root.kids)if(isFolder(k)&&root.kids.length<4)openIds.add(k.id);
  done(T$("Στη βιβλιοθήκη: ")+plural(count,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+".");
}
async function wipe(){
  if(!await ask(T$("Θα σβηστούν οριστικά από αυτόν τον browser η βιβλιοθήκη (")+plural(bookmarks().length,T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+T$(") και ο Κάδος.\nΔεν γίνεται αναίρεση. Οι σελιδοδείκτες του browser σου και τα αρχεία που κατέβασες δεν πειράζονται."),null,{ok:T$("Σβήσε τα όλα")}))return;
  root=null;removed=[];meta={backup:agreed.backup,terms:agreed.terms};undoStack=[];sel.clear();view={type:"all"};links=null;undoState();await save();go("lib");say(T$("Η βιβλιοθήκη σβήστηκε από αυτόν τον browser."));
}

/* ---------- αποποίηση και οδηγίες ---------- */
const agreed={get backup(){return !!meta.backup},get terms(){return !!meta.terms}}, opened=new Map();
const li=t=>{const e=el("li",{});t.split("**").forEach((x,i)=>e.append(i%2?el("b",{},x):x));return e};
const steps=a=>el("ol",{},a.map(li));
function help(key,start,items){
  const d=el("details",{className:"help"},el("summary",{},T$("Αναλυτικές οδηγίες, βήμα προς βήμα")),steps(items));
  d.open=opened.has(key)?opened.get(key):start; d.ontoggle=()=>opened.set(key,d.open); return d;
}
function disclaimer(){
  const box=(k,text)=>el("label",{className:"opt"},el("input",{type:"checkbox",checked:agreed[k],onchange:e=>{meta[k]=e.target.checked;save();const y=scrollY;render();scrollTo(0,y)}}),el("b",{},text));
@@DISCLAIMER@@
}
const STEP={
file:[T$("Βεβαιώσου ότι έχεις το αντίγραφο ασφαλείας από το κόκκινο πλαίσιο."),
  T$("Τσεκάρισε **και τα δύο** κουτάκια του πλαισίου (κλικ πάνω στο μικρό τετράγωνο). Χρειάζεται μόνο την πρώτη φορά."),
  T$("Πάτησε **Διάλεξε αρχείο…**. Θα ανοίξει ένα παράθυρο με τα αρχεία σου."),
  T$("Πήγαινε στον φάκελο **Λήψεις** (Downloads) και κάνε διπλό κλικ στο αρχείο των σελιδοδεικτών. Το όνομά του τελειώνει σε **.html** και συνήθως περιέχει τη λέξη bookmarks ή favorites."),
  T$("Αν έχεις ήδη βιβλιοθήκη, θα σε ρωτήσει αν θέλεις **προσθήκη** ή **αντικατάσταση**. Αν δεν είσαι σίγουρος, διάλεξε προσθήκη."),
  T$("Θα δεις τους σελιδοδείκτες σου στη **Βιβλιοθήκη**. Μένουν εκεί και όταν κλείσεις τη σελίδα.")],
lib:[T$("**Προσθήκη:** πάτησε πάνω δεξιά **+ Νέος σελιδοδείκτης**, επικόλλησε τη διεύθυνση και πάτησε Αποθήκευση."),
  T$("**Άνοιγμα:** κλικ στον τίτλο. Ανοίγει σε νέα καρτέλα."),
  T$("**Επεξεργασία:** πάτησε το μολύβι ✎ για να αλλάξεις τίτλο, διεύθυνση, φάκελο, ετικέτες ή σημείωση."),
  T$("**Αγαπημένα:** πάτησε το ☆. Θα τα βρίσκεις όλα μαζί αριστερά, στο ★ Αγαπημένα."),
  T$("**Ετικέτες:** λέξεις που βάζεις εσύ, π.χ. «συνταγές». Ένας σελιδοδείκτης είναι σε έναν φάκελο, αλλά μπορεί να έχει πολλές ετικέτες."),
  T$("**Αναζήτηση:** ψάχνει παντού, και στις σημειώσεις. Δεν πειράζει αν ξεχάσεις τους τόνους."),
  T$("**Πολλοί μαζί:** τσέκαρε όσους θέλεις (με Shift πιάνεις ολόκληρη σειρά). Εμφανίζονται κουμπιά για μετακίνηση, ετικέτες και κάδο. Στη μετακίνηση γράφεις λίγα γράμματα και βρίσκεις αμέσως τον φάκελο."),
  T$("**Σύρσιμο:** πιάσε έναν σελιδοδείκτη με το ποντίκι και άφησέ τον πάνω σε φάκελο. Μέσα σε φάκελο, με «Δική μου σειρά», άφησέ τον πάνω σε άλλον για να μπει πριν από αυτόν. Το ίδιο κάνουν τα κουμπιά ↑ και ↓."),
  T$("**Πλήκτρα:** / πάει στην αναζήτηση, N φτιάχνει νέο σελιδοδείκτη, Delete στέλνει τους επιλεγμένους στον Κάδο, Ctrl+Z κάνει αναίρεση."),
  T$("**Λάθος;** Πάτησε **Αναίρεση**. Θυμάται τις τελευταίες 15 αλλαγές, μέχρι να κλείσεις τη σελίδα. Ό,τι έσβησες μένει στον **Κάδο** και μετά.")],
dups:[T$("**Διπλότυπο** είναι η ίδια διεύθυνση αποθηκευμένη δύο ή περισσότερες φορές."),
  T$("Στη λίστα, κάθε γραμμή με κουτάκι είναι ένα αντίγραφο και δείχνει σε ποιον φάκελο βρίσκεται."),
  T$("**Τσεκαρισμένο σημαίνει: θα σβηστεί.** Ατσέκαριστο σημαίνει: θα μείνει."),
  T$("Ο εύκολος τρόπος: στο αναπτυσσόμενο κουτί διάλεξε τον φάκελο που θεωρείς «σωστό» και πάτησε **Πρότεινε τι να σβηστεί**. Ακόμα δεν σβήνεται τίποτα."),
  T$("Κοίτα τη λίστα. Με **Επόμενα** αλλάζεις σελίδα και με την αναζήτηση βρίσκεις κάτι συγκεκριμένο. Ξετσεκάρισε ό,τι θέλεις να κρατήσεις."),
  T$("Πάτησε **Στον κάδο τα τσεκαρισμένα**, διάβασε το μήνυμα και πάτησε **Ναι, συνέχισε**. Αν διστάζεις, πάτησε **Άκυρο**."),
  T$("Μετάνιωσες; Πάτησε **Αναίρεση** ή βρες τα στον **Κάδο**.")],
folders:[T$("Αυτό το βήμα δεν είναι υποχρεωτικό."),
  T$("Ο αριθμός σε παρένθεση δείχνει πόσους σελιδοδείκτες έχει μέσα ο φάκελος, μαζί με τους υποφακέλους του."),
  T$("**Μετονομασία:** γράψε το νέο όνομα και πάτησε Αποθήκευση."),
  T$("**Συγχώνευση:** διάλεξε σε ποιον φάκελο θα πάνε τα περιεχόμενα. Ο παλιός φάκελος εξαφανίζεται, τα περιεχόμενά του όχι. Υποφάκελοι με ίδιο όνομα ενώνονται."),
  T$("**Διαγραφή:** σβήνεται ο φάκελος **και όλα όσα έχει μέσα** πηγαίνουν στον Κάδο."),
  T$("Τον φάκελο της γραμμής σελιδοδεικτών του browser (Bookmarks bar, Αγαπημένα) καλύτερα **μην τον σβήσεις και μην τον συγχωνεύσεις** σε άλλον."),
  T$("Αν έκανες συγχωνεύσεις, ξαναδές τα **Διπλότυπα**: μπορεί να δημιουργήθηκαν νέα.")],
links:[T$("Ο βοηθός δουλεύει **μόνο σε Windows**. Σε Mac, Linux ή κινητό προσπέρασε αυτό το βήμα."),
  T$("Κατέβασε πρώτα το ZIP της εφαρμογής από τη σελίδα της στο ferelis.gr, αν δεν το έχεις. Κάνε αποσυμπίεση: δεξί κλικ στο zip, **Εξαγωγή όλων** (Extract All), **Εξαγωγή**."),
  T$("Από την καρτέλα **Αρχείο και αντίγραφα** κατέβασε το αρχείο της βιβλιοθήκης σου. Αυτό θα ελεγχθεί."),
  T$("Βεβαιώσου ότι είσαι στο δίκτυο του σπιτιού σου και **όχι** σε δίκτυο δουλειάς."),
  T$("Στον φάκελο **VeagleBookmarkManager** κάνε διπλό κλικ στο **Check-Links** (ή Check-Links.bat). Θα ανοίξει ένα μαύρο παράθυρο."),
  T$("Αν τα Windows βγάλουν προειδοποίηση ασφαλείας, σταμάτα και σκέψου: συνέχισε **μόνο** αν ξέρεις από πού πήρες το αρχείο και το εμπιστεύεσαι. Αν δεν είσαι σίγουρος, κλείσε το. Σε υπολογιστή εταιρείας μπορεί να είναι κλειδωμένο: μην προσπαθήσεις να το παρακάμψεις."),
  T$("Διάλεξε το αρχείο σελιδοδεικτών, διάβασε τις προειδοποιήσεις, γράψε **NAI** και πάτησε Enter."),
  T$("Περίμενε. Με πολλούς σελιδοδείκτες μπορεί να χρειαστούν αρκετά λεπτά. Μην κλείσεις το παράθυρο."),
  T$("Όταν γράψει «Έτοιμο», γύρνα εδώ, πάτησε **Φόρτωσε αποτελέσματα…** και διάλεξε το **link-results.json** από τον φάκελο VeagleBookmarkManager."),
  T$("**✖** σημαίνει ότι δεν ανοίγει. **?** σημαίνει αβέβαιο: κάνε κλικ στη διεύθυνση για να τη δεις πριν αποφασίσεις. Μην ανοίγεις διευθύνσεις που δεν εμπιστεύεσαι.")],
save:[T$("Πάτησε **Κατέβασε το αρχείο**. Θα αποθηκευτεί στις **Λήψεις** με όνομα **veagle-bookmarks** και τη σημερινή ημερομηνία."),
  T$("Κράτησέ το σαν αντίγραφο ασφαλείας, καλύτερα και σε USB. Με το ίδιο αρχείο μεταφέρεις τη βιβλιοθήκη σε άλλον υπολογιστή: το φορτώνεις εκεί από αυτή την καρτέλα."),
  T$("**Ο browser σου δεν αλλάζει μόνος του.** Για να περάσεις το αρχείο μέσα του, ακολούθησε την καρτέλα **Οδηγίες**."),
  T$("Οι ετικέτες και οι σημειώσεις γράφονται στο αρχείο και διαβάζονται ξανά εδώ. Ο Chrome και άλλοι browsers μπορεί να τις **αγνοήσουν** στη δική τους εισαγωγή. Οι διευθύνσεις και οι φάκελοι περνούν."),
  T$("Ο Κάδος δεν μπαίνει στο αρχείο.")]
};
@@BROWSERS@@
function guideView(){
  return [card(T$("Πώς δουλεύει η Βιβλιοθήκη"),steps(STEP.lib)),
@@GUIDE@@
}

/* ---------- βοηθητικά ---------- */
const stat=(n,t)=>el("div",{},el("b",{},String(n)),el("span",{className:"mute"},t));
const short=u=>u.length>160?u.slice(0,157)+"…":u;
const when=t=>new Date(t).toLocaleString(LOC$(),{dateStyle:"short",timeStyle:"short"});
const stamp=()=>{const d=new Date(),p=x=>String(x).padStart(2,"0");return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())};
function check(set,b,extra){
  const lab=el("label",{className:"copy"+(set.has(b.n.id)?" on":"")});
  const box=el("input",{type:"checkbox","data-ck":b.n.id,checked:set.has(b.n.id),onchange:()=>{box.checked?set.add(b.n.id):set.delete(b.n.id);const y=scrollY;render();scrollTo(0,y);$('[data-ck="'+b.n.id+'"]')?.focus({preventScroll:true})}});
  lab.append(box,el("span",{},el("span",{className:"path"},T$("Σβήσε: ")+pathText(b.path)),extra?el("div",{className:"u"},extra):""));
  return lab;
}
function pagedList(items,draw){
  const size=40, pages=Math.max(1,Math.ceil(items.length/size)); page=Math.min(page,pages-1);
  const search=el("input",{type:"search",placeholder:T$("Αναζήτηση και Enter"),"aria-label":T$("Αναζήτηση στη λίστα"),value:query,onchange:e=>{query=e.target.value;page=0;render()}});
  const prev=btn(T$("← Προηγούμενα"),()=>{page--;render()}), next=btn(T$("Επόμενα →"),()=>{page++;render()});
  prev.disabled=!page; next.disabled=page>=pages-1;
  return [el("div",{className:"row"},search),...(items.length?items.slice(page*size,(page+1)*size).map(draw):[el("p",{className:"mute"},T$("Δεν υπάρχει κάτι εδώ."))]),
    pages>1?el("div",{className:"row"},prev,el("span",{},T$("Σελίδα ")+(page+1)+T$(" από ")+pages),next):""];
}
async function rename(id){
  const f=index().get(id); if(!f)return;
  const input=el("input",{type:"text",value:f.n.name,"data-first":""});
  if(!await ask(T$("Μετονομασία φακέλου"),field(T$("Νέο όνομα"),input),{ok:T$("Αποθήκευση"),check:()=>input.value.trim()?"":T$("Γράψε ένα όνομα.")}))return;
  const x=index().get(id); if(!x)return say(T$("Ο φάκελος δεν υπάρχει πια."));
  snapshot(); x.n.name=input.value.trim(); done(T$("Ο φάκελος μετονομάστηκε."));
}
function mergeInto(src,dst){
  for(const k of src.kids){
    const twin=isFolder(k)&&dst.kids.find(d=>isFolder(d)&&d!==k&&d.name===k.name);
    if(twin)mergeInto(k,twin); else dst.kids.push(k);
  }
  src.kids=[];
}
async function merge(id){
  const f=index().get(id); if(!f)return;
  const ban=banOf([id]), targets=folders().filter(x=>!ban.has(x.n.id));
  if(!targets.length)return say(T$("Δεν υπάρχει άλλος φάκελος."));
  const s=el("select",{},targets.map(x=>el("option",{value:String(x.n.id),"data-path":pathText(x.path)},pathText(x.path))));
  if(!await ask(T$("Μεταφορά όλου του περιεχομένου του «")+f.n.name+T$("» σε άλλο φάκελο. Ο «")+f.n.name+T$("» μετά φεύγει."),folderField(T$("Στον φάκελο"),s,true),{ok:T$("Συγχώνευση"),check:()=>noFolder(s)}))return;
  const m=index(), a=m.get(id), b=m.get(Number(s.value)); if(!a||!b)return say(T$("Ο φάκελος δεν υπάρχει πια."));
  snapshot(); a.parent.kids.splice(a.parent.kids.indexOf(a.n),1); mergeInto(a.n,b.n);
  if(view.type==="folder"&&!index().has(view.id))view={type:"folder",id:b.n.id};
  done(T$("Η συγχώνευση έγινε."));
}
async function delFolder(id){
  const f=index().get(id); if(!f)return;
  if(!await ask(T$("Θα σβηστεί ο φάκελος «")+f.n.name+T$("». Στον Κάδο: ")+plural(countIn(f.n),T$("σελιδοδείκτης"),T$("σελιδοδείκτες"))+"."+(isBar(f.n)?T$("\nΠροσοχή: είναι η γραμμή σελιδοδεικτών του browser σου."):"")+T$("\nΜπορείς να το αναιρέσεις.")))return;
  const s=index().get(id); if(!s)return;
  snapshot(); walk(s.n,s.path.concat(s.n.name),(n,path)=>{if(n.url!=null)trash(n,path,T$("διαγραφή φακέλου"))});
  s.parent.kids.splice(s.parent.kids.indexOf(s.n),1);
  if(view.type==="folder"&&!index().has(view.id))view=s.parent.id?{type:"folder",id:s.parent.id}:{type:"all"};
  done(T$("Ο φάκελος σβήστηκε."));
}
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
function exportHtml(){
  const at=o=>Object.entries(o).filter(([k])=>k!=="href").map(([k,v])=>" "+k.toUpperCase()+'="'+esc(v)+'"').join("");
  const dd=(k,ind)=>k.desc?ind+"<DD>"+esc(k.desc)+"\n":"";
  function rec(n,ind){return n.kids.map(k=>k.sep?ind+"<HR>\n":isFolder(k)
    ?ind+"<DT><H3"+at(k.attrs)+">"+esc(k.name)+"</H3>\n"+dd(k,ind)+ind+"<DL><p>\n"+rec(k,ind+"    ")+ind+"</DL><p>\n"
    :ind+'<DT><A HREF="'+esc(k.url)+'"'+at(k.attrs)+">"+esc(k.title)+"</A>\n"+dd(k,ind)).join("")}
  return T$('<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<!-- Δημιουργήθηκε με Veagle Bookmark Manager · ferelis.gr -->\n<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">\n<TITLE>Bookmarks</TITLE>\n<H1>Bookmarks</H1>\n<DL><p>\n')+rec(root,"    ")+"</DL><p>\n";
}
function download(name,text,type){
  const a=el("a",{href:URL.createObjectURL(new Blob([text],{type:type+";charset=utf-8"})),download:name});
  document.body.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(a.href),5000); say(T$("Κατέβηκε το αρχείο ")+name+".");
}

/* ---------- εκκίνηση ---------- */
$("#logo").src=$("link[rel=icon]").href;
$("#undo").onclick=undo; $("#add").onclick=()=>edit(0);
addEventListener("beforeunload",e=>{if(pending||(failed&&root))e.preventDefault()});
addEventListener("keydown",e=>{
  if($("#dlg").open||/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)&&e.target.type!=="checkbox")return;
  if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.code==="KeyZ"){e.preventDefault();undo();return}
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.code==="KeyN"){e.preventDefault();edit(0)}
  else if(tab==="lib"&&root&&e.key==="/"){e.preventDefault();$("#q").focus()}
  else if(tab==="lib"&&e.key==="Delete"&&sel.size)binSelected();
});
try{channel=new BroadcastChannel("veaglebookmarks");channel.onmessage=refresh}catch(e){}
document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh()});
function fromHash(){ // από το κουμπί «+ Στο Veagle»: το # δεν φεύγει ποτέ προς τον server
  if(!location.hash.startsWith("#add="))return;
  const p=new URLSearchParams(location.hash.slice(1)), url=p.get("add")||""; history.replaceState(null,"",location.pathname+location.search);
  if(/^https?:\/\//i.test(url)&&!$("#dlg").open)edit(0,{url,title:(p.get("title")||"").slice(0,300)});
}
addEventListener("hashchange",fromHash);
(async()=>{
  try{await load()}catch(e){warn(T$("⚠ Ο browser δεν επιτρέπει αποθήκευση σε αυτή τη σελίδα (π.χ. ανώνυμο παράθυρο). Μπορείς να δουλέψεις, αλλά κατέβασε το αρχείο σου πριν κλείσεις."))}
  render(); fromHash();
})();
