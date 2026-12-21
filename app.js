(async()=>{
const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const safeSources=h=>{const d=document.createElement("div");d.innerHTML=h;d.querySelectorAll("*").forEach(n=>{if(n.tagName!=="A"){n.replaceWith(document.createTextNode(n.textContent));return}const u=n.getAttribute("href")||"";[...n.attributes].forEach(a=>n.removeAttribute(a.name));if(/^https:\/\//.test(u)){n.setAttribute("href",u);n.setAttribute("target","_blank");n.setAttribute("rel","noopener")}});return d.innerHTML};
const [events,posts,meta]=await Promise.all(["data/events.json","data/posts.json","data/meta.json"].map(u=>fetch(u,{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null)));
const NAMES={baaz:"Baaz",sikhri:"SikhRI",ramblings:"Ramblings of a Sikh"};
if(meta){const c=meta.counts||{};$("#meta").textContent=`${(events||[]).length} events · ${c.baaz||0} Baaz · ${c.sikhri||0} SikhRI · ${c.ramblings||0} Ramblings · updated ${new Date(meta.updated).toLocaleDateString(undefined,{year:"numeric",month:"short",day:"numeric"})}`}
// timeline
const ev=(events||[]).slice().sort((a,b)=>(a.year-b.year)||((a.month||0)-(b.month||0))||((a.day||0)-(b.day||0)));
const groups=[];ev.forEach(e=>{if(!groups.length||groups[groups.length-1].name!==e.group)groups.push({name:e.group,items:[]});groups[groups.length-1].items.push(e)});
const gid=n=>"era-"+String(n).toLowerCase().replace(/[^a-z0-9]+/g,"-");
$("#eras").innerHTML=groups.map(g=>`<a href="#${gid(g.name)}">${esc(g.name)}</a>`).join("");
$("#tl").innerHTML=groups.map(g=>`<li class="era-h" id="${gid(g.name)}">${esc(g.name)}</li>`+g.items.map(e=>`<li class="ev" id="${esc(e.id)}"><a class="date" href="#${esc(e.id)}">${esc(e.display_date)}</a><div class="card${e.media?" has-img":""}"><div><h3>${esc(e.headline)}</h3><p>${esc(e.text)}</p><p class="src">Sources: ${safeSources(e.sources)}</p></div>${e.media?`<figure><img loading="lazy" src="${esc(e.media)}" alt="${esc(e.caption)}"><figcaption>${esc(e.caption)}</figcaption></figure>`:""}</div></li>`).join("")).join("");
$("#tl").addEventListener("click",ev=>{if(ev.target.tagName==="IMG"){const d=document.createElement("div");d.className="lb";d.innerHTML=`<img src="${esc(ev.target.src)}" alt="">`;d.onclick=()=>d.remove();document.body.appendChild(d)}});
// sources
let src=new Set(Object.keys(NAMES)),q="",shown=60;
$("#srcchips").innerHTML=Object.entries(NAMES).map(([k,v])=>`<button aria-pressed="true" data-k="${k}">${v}</button>`).join("");
$("#srcchips").onclick=e=>{const b=e.target.closest("button");if(!b)return;const k=b.dataset.k;src.has(k)?src.delete(k):src.add(k);b.setAttribute("aria-pressed",src.has(k));shown=60;render()};
$("#q").oninput=e=>{q=e.target.value.toLowerCase();shown=60;render()};
$("#more").onclick=()=>{shown+=60;render()};
function render(){const list=(posts||[]).filter(p=>src.has(p.source)&&(!q||[p.title,p.subtitle,p.author,(p.tags||[]).join(" ")].join(" ").toLowerCase().includes(q)));
$("#count").textContent=`${list.length} pieces`;
$("#posts").innerHTML=list.slice(0,shown).map(p=>`<li class="post"><time>${esc(p.date)}</time><div><h3><span class="badge b-${esc(p.source)}">${esc(NAMES[p.source]||p.source)}</span><a href="${/^https:\/\//.test(p.url)?esc(p.url):"#"}" target="_blank" rel="noopener">${esc(p.title)}</a></h3>${p.subtitle?`<p>${esc(p.subtitle)}</p>`:""}${p.author?`<p>${esc(p.author)}${(p.tags||[]).length?" · "+esc(p.tags.join(", ")):""}</p>`:""}</div></li>`).join("");
$("#more").hidden=list.length<=shown}
render();
// tabs
function show(v){document.querySelectorAll(".tabs button").forEach(b=>b.setAttribute("aria-selected",b.dataset.view===v));document.querySelectorAll(".view").forEach(s=>s.hidden=s.id!==v)}
document.querySelectorAll(".tabs button").forEach(b=>b.onclick=()=>{show(b.dataset.view);history.replaceState(null,"",b.dataset.view==="sources"?"#sources":location.pathname)});
if(location.hash==="#sources")show("sources");else if(location.hash){const t=document.getElementById(location.hash.slice(1));if(t)t.scrollIntoView()}
})();
