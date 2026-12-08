"use strict";
const D=window.CATALOGUE,$=s=>document.querySelector(s),esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),money=p=>"£"+(p/100).toFixed(2),fmt=n=>Number(n).toLocaleString("en-GB");
let S={tab:"browse",snapshot:0,q:"",cat:"",rating:"",min:"",max:"",stock:false,sort:"source",page:0,filters:false,changePage:0,kind:""};
const pageSize=()=>matchMedia("(max-width:850px)").matches?5:8;const snap=()=>D.snapshots[S.snapshot];
const heading=(k,h,p)=>'<p class="kicker">'+k+'</p><div class="heading"><div><h1>'+h+'</h1><p class="sub">'+p+'</p></div></div>';
const stat=(l,v,s)=>'<div class="stat"><small>'+l+'</small><strong>'+v+'</strong><small>'+s+'</small></div>';
const options=(a,v)=>a.map(([k,l])=>'<option value="'+esc(k)+'" '+(String(k)===String(v)?"selected":"")+'>'+esc(l)+'</option>').join("");
function filtered(){
 let a=snap().books.filter(b=>(!S.q||(b.title+" "+b.upc).toLowerCase().includes(S.q.toLowerCase().trim()))&&(!S.cat||b.category===S.cat)&&(!S.rating||b.rating===+S.rating)&&(!S.stock||b.stock>0)&&(S.min===""||b.pence>=Math.round(+S.min*100))&&(S.max===""||b.pence<=Math.round(+S.max*100)));
 if(S.sort==="price")a.sort((a,b)=>a.pence-b.pence);if(S.sort==="price-desc")a.sort((a,b)=>b.pence-a.pence);if(S.sort==="title")a.sort((a,b)=>a.title.localeCompare(b.title));if(S.sort==="stock")a.sort((a,b)=>b.stock-a.stock);return a;
}
function filters(){
 const a=snap().audit, cats=Object.keys(a.categories).sort(),max=Math.max(...Object.values(a.categories));
 return '<aside class="panel '+(S.filters?"expanded":"")+'"><div class="filterhead"><h2>Refine</h2><button class="textbtn" id="reset">Reset</button></div><div class="filters"><div><label for="snapshot">Snapshot</label><select id="snapshot">'+options(D.snapshots.map((s,i)=>[i,s.name.replace("scraped_books_data_","").replace(".csv","")]),S.snapshot)+'</select></div><div><label for="q">Title or UPC</label><input id="q" class="search" type="search" placeholder="Search the catalogue" value="'+esc(S.q)+'"></div><div><label for="cat">Category</label><select id="cat">'+options([["","All categories"],...cats.map(x=>[x,x])],S.cat)+'</select></div><div><label for="rating">Rating</label><select id="rating">'+options([["","Any rating"],...Array.from({length:5},(_,i)=>[i+1,(i+1)+" stars"])],S.rating)+'</select></div><div class="pair"><div><label for="min">Min £</label><input id="min" type="number" min="0" step=".01" value="'+esc(S.min)+'" placeholder="0"></div><div><label for="max">Max £</label><input id="max" type="number" min="0" step=".01" value="'+esc(S.max)+'" placeholder="Any"></div></div><label><input id="stock" type="checkbox" '+(S.stock?"checked":"")+'> In stock only</label><div><label for="sort">Order by</label><select id="sort">'+options([["source","Source order"],["title","Title A–Z"],["price","Price low to high"],["price-desc","Price high to low"],["stock","Stock high to low"]],S.sort)+'</select></div></div><div class="rule"></div><div class="categorybars"><div class="label">Largest categories · entire snapshot</div>'+Object.entries(a.categories).slice(0,5).map(([c,n])=>'<div class="catrow"><button data-cat="'+esc(c)+'">'+esc(c)+'</button><span style="text-align:right">'+fmt(n)+'</span><div class="track"><span style="width:'+n/max*100+'%"></span></div></div>').join("")+'</div></aside>';
}
function warning(title){return /â\u0080|â€|Ã|\ufffd/.test(title)}
function shownTitle(title){return title.replace(/[\u0080-\u009f]/g,"�")}
function rowsView(){
 const rows=filtered(),n=rows.length,pages=Math.max(1,Math.ceil(n/pageSize()));S.page=Math.min(S.page,pages-1);
 const visible=rows.slice(S.page*pageSize(),(S.page+1)*pageSize());
 const avg=n?money(rows.reduce((a,b)=>a+b.pence,0)/n):"—";
 return '<div class="toolbar"><div><h2>Book register</h2><p id="count" aria-live="polite">'+fmt(n)+' matching books · mean '+avg+'</p><p class="activefilters">'+[S.q&&("Title/UPC: "+S.q),S.cat,S.rating&&(S.rating+" stars"),S.min&&("Min £"+S.min),S.max&&("Max £"+S.max),S.stock&&"In stock"].filter(Boolean).map(esc).join(" · ")+'</p></div><div class="actions"><button class="btn secondary" data-export="csv" '+(!n?"disabled":"")+'>CSV</button><button class="btn" data-export="json" '+(!n?"disabled":"")+'>JSON</button></div></div><div class="tablewrap"><table><thead><tr><th>Title / category</th><th class="num">Price</th><th class="num">Rating</th><th class="num desktop-col">Stock</th></tr></thead><tbody>'+visible.map(b=>'<tr><td><button class="openbook" data-book="'+esc(b.upc)+'"><span class="booktitle">'+esc(shownTitle(b.title))+'</span><span class="category">'+esc(b.category)+(warning(b.title)?' <span class="warn">· Encoding warning</span>':'')+'</span></button></td><td class="num">'+money(b.pence)+'</td><td class="num rating">'+b.rating+' / 5</td><td class="num desktop-col">'+fmt(b.stock)+'</td></tr>').join("")+'</tbody></table></div>'+(!n?'<p class="empty">No books match these filters.</p>':'')+'<div class="pagebar"><span>'+ (n?fmt(S.page*pageSize()+1)+"–"+fmt(Math.min(n,(S.page+1)*pageSize())):"0")+' of '+fmt(n)+'</span><div><button class="btn secondary" data-page="-1" '+(!S.page?"disabled":"")+'>Previous</button><button class="btn secondary" data-page="1" '+(S.page>=pages-1?"disabled":"")+'>Next</button></div></div>';
}
function browse(){
 const a=snap().audit;
 return heading("01 / THE BOOK REGISTER","Browse the book catalogue","Browse the original structured export. Filter by title, category, price, rating and recorded availability.")+'<div class="summary">'+stat("Books",fmt(a.rows),"Validated records")+stat("Categories",fmt(Object.keys(a.categories).length),"Source labels")+stat("Mean price","£"+a.mean_price_gbp,"Entire snapshot")+stat("Encoding warnings",fmt(a.warnings.possible_title_encoding_error||0),"Original titles retained")+'</div><button class="btn secondary mobile-filter" id="toggle" aria-expanded="'+S.filters+'">'+(S.filters?"Hide filters":"Show filters")+'</button><div class="layout">'+filters()+'<section class="panel" id="register">'+rowsView()+'</section></div>';
}
function changesTable(){
 const c=D.comparison,rows=c.changes.filter(x=>!S.kind||x.kind===S.kind),pages=Math.max(1,Math.ceil(rows.length/pageSize()));S.changePage=Math.min(S.changePage,pages-1);
 const desc=(x,k)=>x?(k==="pence"?money(x[k]):esc(x[k])):"—";
 return '<div class="toolbar"><h2>Change register</h2><div class="actions"><select id="kind" aria-label="Change type">'+options([["","All changes"],["Added","Added"],["Removed","Removed"],["Changed","Changed"]],S.kind)+'</select><button class="btn secondary" data-export="changes">Export JSON</button></div></div><div class="tablewrap"><table class="comparetable"><thead><tr><th>Book</th><th>Type</th><th>Details</th></tr></thead><tbody>'+rows.slice(S.changePage*pageSize(),(S.changePage+1)*pageSize()).map(x=>'<tr><td>'+esc((x.after||x.before).title)+'</td><td>'+x.kind+'</td><td class="cmpfields">'+(x.fields.map(k=>esc(k)+": "+desc(x.before,k)+" → "+desc(x.after,k)).join("<br>")||"UPC "+esc(x.upc))+'</td></tr>').join("")+'</tbody></table></div>'+(!rows.length?'<p class="empty">No changes in the selected comparison.</p>':'')+'<div class="pagebar"><span>'+fmt(rows.length)+' changes</span><div><button class="btn secondary" data-change-page="-1" '+(!S.changePage?"disabled":"")+'>Previous</button><button class="btn secondary" data-change-page="1" '+(S.changePage>=pages-1?"disabled":"")+'>Next</button></div></div>';
}
function composition(a,b){
 const ca=a.audit.categories,cb=b.audit.categories,labels=[...new Set([...Object.keys(ca),...Object.keys(cb)])];
 const changed=labels.filter(k=>(ca[k]||0)!==(cb[k]||0)).sort((x,y)=>Math.abs((cb[y]||0)-(ca[y]||0))-Math.abs((cb[x]||0)-(ca[x]||0)));
 const shown=changed.length?changed.slice(0,8):labels.sort((x,y)=>(ca[y]||0)-(ca[x]||0)).slice(0,5);
 const c=D.comparison;
 return '<div class="two" style="margin-top:16px"><section class="panel"><h2>Category composition</h2><p class="note">'+(changed.length?fmt(changed.length)+' category counts changed. Showing the eight largest differences.':'No category counts changed. Five largest categories shown.')+'</p><table><thead><tr><th>Category</th><th class="num">A</th><th class="num">B</th><th class="num">Δ</th></tr></thead><tbody>'+shown.map(k=>{const d=(cb[k]||0)-(ca[k]||0);return '<tr><td>'+esc(k)+'</td><td class="num">'+fmt(ca[k]||0)+'</td><td class="num">'+fmt(cb[k]||0)+'</td><td class="num">'+(d>0?"+":"")+fmt(d)+'</td></tr>'}).join("")+'</tbody></table></section><section class="panel"><h2>Matched-record field changes</h2><p class="note">A record can change in more than one field. Counts exclude additions and removals.</p><table><tbody>'+[["Title","title"],["Price","pence"],["Rating","rating"],["Stock","stock"],["Category","category"],["Detail URL","url"]].map(([l,k])=>'<tr><td>'+l+'</td><td class="num">'+fmt(c.fields[k]||0)+'</td></tr>').join("")+'</tbody></table></section></div>';
}
function compare(){
 const c=D.comparison,[a,b]=D.snapshots;
 return heading("02 / SNAPSHOT COMPARISON","What actually changed?","Compare records by UPC, not by row order or a filename date.")+'<div class="notice"><b>'+(c.identical_bytes?"Identical source files":"Different source files")+'</b><br>'+(c.identical_bytes?"Both snapshots have the same Git blob hash. The filenames alone do not prove independently observed changes.":"Different bytes do not necessarily mean different product values. The comparison uses normalised ratings, prices and quantities.")+'</div><div class="summary">'+stat("Matched",fmt(c.matched),"Same UPC")+stat("Added",fmt(c.added),"Only in second")+stat("Removed",fmt(c.removed),"Only in first")+stat("Changed",fmt(c.changed),"Matched records")+'</div><div class="two"><section class="panel"><h2>Snapshot A</h2><p>'+esc(a.name)+'</p><p class="mono">'+a.audit.git_blob+'</p></section><section class="panel"><h2>Snapshot B</h2><p>'+esc(b.name)+'</p><p class="mono">'+b.audit.git_blob+'</p></section></div>'+composition(a,b)+'<section class="panel" style="margin-top:16px" id="changes">'+changesTable()+'</section>';
}
function quality(){
 return heading("03 / SOURCE CHECKS","Snapshot validation","Structural checks and encoding warnings are kept separate.")+'<div class="two">'+D.snapshots.map(s=>'<section class="panel"><h2>'+esc(s.name.replace("scraped_books_data_","").replace(".csv",""))+'</h2><p class="mono">'+s.audit.git_blob+'</p><table><tbody>'+[["Rows",s.audit.rows],["Unique UPCs",s.audit.unique_upcs],["Structural issues",Object.values(s.audit.issues).reduce((a,b)=>a+b,0)],["Possible title encoding errors",s.audit.warnings.possible_title_encoding_error||0],["Original hash matches",s.audit.matches_original_snapshot?"Yes":"No"]].map(([k,v])=>'<tr><td>'+k+'</td><td class="num">'+esc(v)+'</td></tr>').join("")+'</tbody></table></section>').join("")+'</div><section class="panel" style="margin-top:16px"><h2>Collection and validation</h2><p class="note">The audit checks schema, duplicate identifiers, ratings, prices, stock consistency and detail URLs. The resumable collector saves completed pages and book records in a SQLite checkpoint. An audited final CSV is published only when the expected count is met.</p><p class="note">The historical title strings are unchanged, including possible encoding errors. This practice website assigns prices and ratings artificially. No claim about real retail demand can be made.</p></section>';
}
let lastMobile=matchMedia("(max-width:850px)").matches;
window.addEventListener("resize",()=>{const mobile=matchMedia("(max-width:850px)").matches;if(mobile!==lastMobile){lastMobile=mobile;S.page=0;S.changePage=0;render()}});
function render(){
 if(!D){$("#view").textContent="Generate the catalogue data before opening the workbench.";return;}
 $("#view").innerHTML=S.tab==="browse"?browse():S.tab==="compare"?compare():quality();
 document.querySelectorAll("nav button").forEach(b=>{if(b.dataset.tab===S.tab)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")});
}
function download(name,data,type){const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function csvCell(x){let s=String(x);if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
function exportData(kind){
 if(kind==="changes"){const c=D.comparison;download("catalogue-changes.json",JSON.stringify({...c,filter:S.kind||"all",changes:c.changes.filter(x=>!S.kind||x.kind===S.kind)},null,2),"application/json");return}
 const a=filtered();if(kind==="json"){download("catalogue-filtered.json",JSON.stringify(a,null,2),"application/json");return}
 const keys=["Title","Rating","Price","UPC","Availability","Quantity_Available","Category","More_Info"];
 download("catalogue-filtered.csv",keys.join(",")+"\r\n"+a.map(b=>[b.title,b.rating,(b.pence/100).toFixed(2),b.upc,b.stock>0,b.stock,b.category,b.url].map(csvCell).join(",")).join("\r\n"),"text/csv;charset=utf-8");
}
function book(upc){
 const b=snap().books.find(x=>x.upc===upc);if(!b)return;
 const trigger=document.activeElement;const d=document.createElement("dialog");d.setAttribute("aria-label",b.title);d.innerHTML='<button class="btn secondary close">Close</button><p class="kicker">'+esc(b.category)+'</p><h2>'+esc(shownTitle(b.title))+'</h2>'+(warning(b.title)?'<p class="note">This historical title contains a possible encoding error. The original string is retained in downloads.</p>':'')+'<dl><dt>Recorded price</dt><dd>'+money(b.pence)+'</dd><dt>Rating</dt><dd>'+b.rating+' / 5</dd><dt>Available copies</dt><dd>'+fmt(b.stock)+'</dd><dt>UPC</dt><dd class="mono">'+esc(b.upc)+'</dd></dl><a href="'+esc(b.url)+'" target="_blank" rel="noopener noreferrer">Open source detail page</a>';
 document.body.append(d);d.querySelector("button").onclick=()=>d.close();d.addEventListener("close",()=>{d.remove();trigger?.focus()});d.showModal();
}
document.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b||!D)return;
 if(b.dataset.tab){S.tab=b.dataset.tab;render();b.focus();return}
 if(b.id==="toggle"){S.filters=!S.filters;render();$("#toggle").focus();return}
 if(b.id==="reset"){Object.assign(S,{q:"",cat:"",rating:"",min:"",max:"",stock:false,sort:"source",page:0});render();$("#reset").focus();return}
 if(b.dataset.book){book(b.dataset.book);return}
 if(b.dataset.export){exportData(b.dataset.export);return}
 if(b.dataset.cat){S.cat=b.dataset.cat;S.page=0;render();$("#cat").focus();return}
 if(b.dataset.page){S.page+=+b.dataset.page;$("#register").innerHTML=rowsView();document.querySelector('[data-page="'+b.dataset.page+'"]:not(:disabled)')?.focus();return}
 if(b.dataset.changePage){S.changePage+=+b.dataset.changePage;$("#changes").innerHTML=changesTable();return}
});
document.addEventListener("input",e=>{
 const k=e.target.id;if(!["q","min","max"].includes(k)||!D)return;if(e.target.validity&&!e.target.validity.valid)return;
 S[k]=e.target.value;S.page=0;$("#register").innerHTML=rowsView();
});
document.addEventListener("change",e=>{
 const k=e.target.id;if(!D)return;
 if(k==="kind"){S.kind=e.target.value;S.changePage=0;$("#changes").innerHTML=changesTable();$("#kind").focus();return}
 if(k==="snapshot"){S.snapshot=+e.target.value;S.cat="";S.page=0;render();$("#snapshot").focus();return}
 if(["cat","rating","sort","stock"].includes(k)){S[k]=k==="stock"?e.target.checked:e.target.value;S.page=0;$("#register").innerHTML=rowsView()}
});
render();
