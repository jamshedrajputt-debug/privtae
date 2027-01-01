'use strict';
// Shared presentation of the verified Etsy catalogue. No invented inventory or pricing.
window.JFlexCollection=(()=>{
 const storeKey={saved:'jflex-saved-pieces-v1',recent:'jflex-recent-pieces-v1'};
 const node=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e};
 const values=v=>String(v||'').split(',').map(s=>s.trim()).filter(Boolean);
 let account=null,accountError=false;
 const api=async(path,data)=>{let r=await fetch(path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-MJ-Request':'1'},body:JSON.stringify(data)});let d=await r.json();if(!r.ok)throw Error(d.error||'Request unavailable');return d};
 const init=async()=>{try{account=await api('/api/account');accountError=false;return account}catch{accountError=true;return null}};
 const localGet=kind=>{try{const a=JSON.parse(localStorage.getItem(storeKey[kind])||'[]');return Array.isArray(a)?a.filter(x=>typeof x==='string'&&/^\d+$/.test(x)).slice(0,256):[]}catch{return[]}};
 const put=(kind,ids)=>{try{localStorage.setItem(storeKey[kind],JSON.stringify(ids));return true}catch{return false}};
 const get=kind=>kind==='saved'&&account?.email?[...account.saved]:localGet(kind);
 const save=async id=>{if(accountError)return null;const ids=get('saved'),on=!ids.includes(id);if(account?.email){try{await api('/api/wishlist',{id,saved:on});account.saved=on?[id,...account.saved.filter(x=>x!==id)]:account.saved.filter(x=>x!==id);return on}catch{return null}}return put('saved',on?[id,...ids]:ids.filter(x=>x!==id))?on:null};
 const importGuest=async()=>{if(!account?.email)throw Error('Sign in first.');let ids=localGet('saved');for(const id of ids){if(!account.saved.includes(id)){await api('/api/wishlist',{id,saved:true});account.saved.unshift(id)}}put('saved',[]);return account.saved};
 const visit=id=>put('recent',[id,...get('recent').filter(x=>x!==id)].slice(0,12));
 const title=p=>{const raw=p.title.replace(/^Sunsiraj Leather Company\s*[-–—:]*\s*/i,'');return raw.split(/\s[–—|]\s|,|\s-\s/)[0].trim()||p.title};
 const url=p=>'/product.html?id='+encodeURIComponent(p.id);
 const money=(p,v=p.price)=>new Intl.NumberFormat('en-US',{style:'currency',currency:p.currency}).format(Number(v));
 const photo=(u,size='600x600')=>u.replace('il_fullxfull.','il_'+size+'.');
 const image=(u,alt,size='600x600',lazy=true)=>{const i=node('img');i.src=photo(u,size);i.alt=alt;i.width=600;i.height=600;i.loading=lazy?'lazy':'eager';i.decoding='async';i.onerror=()=>{if(i.getAttribute('src')!==u)i.src=u;else{i.onerror=null;i.alt='Photo unavailable — view original listing'}};return i};
 const price=p=>{const e=node('div',null,'price-line');e.append(node('strong',money(p)));if(Number(p.original)>Number(p.price))e.append(node('s',money(p,p.original)));return e};
 const link=(p,label,cls)=>{const a=node('a',label,cls);a.href=url(p);return a};
 const wish=(p,changed)=>{const b=node('button','♡','wish-button');b.type='button';const refresh=()=>{const on=get('saved').includes(p.id);b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',String(on));b.setAttribute('aria-label',(on?'Remove from':'Save to')+' wishlist: '+title(p))};refresh();b.dataset.wishId=p.id;b.onclick=async()=>{b.disabled=true;const on=await save(p.id);refresh();document.querySelectorAll('[data-wish-id]').forEach(x=>{if(x.dataset.wishId===p.id){x.textContent=get('saved').includes(p.id)?'♥':'♡';x.setAttribute('aria-pressed',String(get('saved').includes(p.id)));x.setAttribute('aria-label',(get('saved').includes(p.id)?'Remove from':'Save to')+' wishlist: '+title(p))}});b.disabled=false;if(on===null)b.title='Could not update wishlist. Try again.';changed?.(on)};return b};
 const variant=(p,regex)=>(p.variants||[]).filter(v=>regex.test(v.name)).flatMap(v=>values(v.values));
 const tags=p=>values(p.productType).map(t=>t.toLowerCase());
 const normalize=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[’']/g,'').replace(/[^a-z0-9]+/g,' ').trim();
 const aliases={colour:['color'],color:['colour'],grey:['gray'],gray:['grey'],vinyl:['pvc'],pvc:['vinyl'],trousers:['pants'],pants:['trousers'],biker:['motorcycle','moto'],motorcycle:['biker','moto'],cafe:['café'],women:['womens','women'],men:['mens','men']};
 const terms=term=>normalize(term).split(' ').filter(Boolean).slice(0,16);
 const words=w=>[w,...(aliases[w]||[]),...(w.endsWith('s')&&w.length>3?[w.slice(0,-1)]:[]),...(/(?:sses|ches|shes|xes|zes)$/.test(w)?[w.slice(0,-2)]:[])].map(normalize);
 const rank=(p,term)=>{const ts=terms(term);if(!ts.length)return 0;const title=normalize(p.title),details=normalize([p.productType,p.materials,...(Array.isArray(p.variants)?p.variants.map(v=>v.values):[])].join(' '));let score=0;for(const t of ts){const ws=words(t),hits=ws.map(w=>({title:title.split(' ').some(v=>v===w||v===w+'s'||v===w+'es'||v.startsWith(w)&&w.length>=4),detail:details.split(' ').some(v=>v===w||v===w+'s'||v===w+'es'||v.startsWith(w)&&w.length>=4)}));if(!hits.some(h=>h.title||h.detail))return -1;score+=hits.some(h=>h.title)?4:1}return score+(title.includes(normalize(term))?5:0)};
 const match=(p,term)=>rank(p,term)>=0;
 const related=(p,products)=>{const t=new Set(tags(p)),m=new Set(values(p.materials).map(x=>x.toLowerCase()));return products.filter(x=>x.id!==p.id).map(x=>({x,score:tags(x).filter(y=>t.has(y)).length*4+values(x.materials).filter(y=>m.has(y.toLowerCase())).length})).filter(y=>y.score>0).sort((a,b)=>b.score-a.score).slice(0,4).map(y=>y.x)};
 const featuredNames={'4594400427':'Cognac Leather Blazer','4610399515':'Black PVC Midi Dress','4599520689':'Distressed Leather Café Racer','4642586465':'Cropped PVC Biker Jacket','4642581016':'One-Shoulder PVC Mini Dress'};
 const displayTitle=p=>featuredNames[p.id]||title(p);
 const card=(p,{quick,changed,compact=false}={})=>{
  const c=node('article',null,'product etsy-product luxe-piece'),media=node('div',null,'piece-media'),a=link(p,null,'product-photo');
  a.setAttribute('aria-label','View '+p.title);const main=image(p.images[0],p.title,'600x600');main.srcset=photo(p.images[0],'600x600')+' 1x, '+p.images[0]+' 2x';main.onerror=()=>{main.removeAttribute('srcset');if(main.getAttribute('src')!==p.images[0])main.src=p.images[0];else main.onerror=null};a.append(main);
  if(p.images[1]&&matchMedia('(hover: hover) and (pointer: fine)').matches){const alt=image(p.images[1],'');alt.className='piece-second';alt.setAttribute('aria-hidden','true');a.append(alt)}
  media.append(a,wish(p,changed));
  if(quick&&!compact){const q=node('button','Quick view','quick-view');q.type='button';q.onclick=()=>quick(p);media.append(q)}
  const details=node('div',null,'product-info'),name=link(p,displayTitle(p),'piece-name');name.title=p.title;details.append(name,price(p));
  const sizes=[...new Set(variant(p,/size/i))],cols=[...new Set(variant(p,/^primary colou?r$/i))];
  if(cols.length||sizes.length){const row=node('div',null,'piece-variants');
   for(const col of cols.slice(0,4)){const hex=colours[col.toLowerCase()];if(!hex)continue;const dot=node('span',null,'preview-swatch');dot.style.backgroundColor=hex;dot.title=col;dot.setAttribute('role','img');dot.setAttribute('aria-label',col);row.append(dot)}
   if(cols.length>4)row.append(node('span','+'+(cols.length-4),'variant-extra'));
   if(sizes.length)row.append(node('span',sizes.length+' listed sizes','variant-extra'));
   if(row.children.length)details.append(row);
  }
  c.append(media,details);return c
 };
 const colours={black:'#161616',blue:'#305aab',red:'#a5272b',brown:'#70442e',green:'#36734c',pink:'#e49ab4',white:'#f7f3ea',yellow:'#e7c63c',orange:'#db7531',purple:'#734687',gray:'#929292',grey:'#929292',beige:'#cfbca1',gold:'#c7a56a',bronze:'#a46c40',burgundy:'#6c2539','rose gold':'#cb9b8d',silver:'#bfc2c6',copper:'#b56b49','wine red':'#692d36',ivory:'#eee9d5',cream:'#f3e6c9',lavender:'#b4a3d7','light pink':'#f1c4d0'};
 const options=(p,target)=>{const selected=new Map(),summary=node('p','Choose preferences if you wish. Confirm them again on Etsy.','selection-summary');summary.setAttribute('role','status');for(const v of p.variants||[]){const vals=values(v.values);if(!vals.length)continue;const box=node('fieldset',null,'variant-display');box.append(node('legend',v.name));const list=node('div',null,'variant-values');for(const val of vals){const b=node('button',null,'variant-choice');b.type='button';b.setAttribute('aria-pressed','false');const col=/colou?r/i.test(v.name)&&colours[val.toLowerCase()];if(col){const swatch=node('span',null,'swatch');swatch.style.backgroundColor=col;swatch.setAttribute('aria-hidden','true');b.append(swatch)}b.append(node('span',val));b.onclick=()=>{selected.set(v.name,val);list.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));summary.textContent=Array.from(selected,([k,v])=>k+': '+v).join(' · ')+' — preferences only'};list.append(b)}box.append(list);target.append(box)}if(target.children.length)target.append(summary);return selected};
 const describe=(p,target)=>{target.replaceChildren();const parts=String(p.description||'').trim().split(/\n\s*\n/);for(const part of parts){if(!part.trim())continue;let lines=part.trim().split('\n');if(lines.length===1&&part.length<90&&/[A-Z]{3}/.test(part)&&part===part.toUpperCase()){target.append(node('h4',part));continue}if(lines.length>2&&lines.every(l=>l.length<90)){const ul=node('ul');lines.forEach(l=>ul.append(node('li',l.replace(/^[•●-]\s*/,''))));target.append(ul)}else target.append(node('p',part))}};
 const mode=()=>account?.email?'your account':'this browser';
 return {node,values,get,save,visit,title,url,money,photo,image,price,link,wish,variant,match,rank,related,card,api,init,importGuest,mode,localGet,options,describe};
})();
