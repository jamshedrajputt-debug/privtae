'use strict';
// Shared presentation of the verified Etsy catalogue. No invented inventory or pricing.
window.JFlexCollection=(()=>{
 const storeKey={saved:'jflex-saved-pieces-v1',recent:'jflex-recent-pieces-v1'};
 const node=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e};
 const values=v=>String(v||'').split(',').map(s=>s.trim()).filter(Boolean);
 const get=kind=>{try{const a=JSON.parse(localStorage.getItem(storeKey[kind])||'[]');return Array.isArray(a)?a.filter(x=>typeof x==='string'&&/^\d+$/.test(x)).slice(0,256):[]}catch{return[]}};
 const put=(kind,ids)=>{try{localStorage.setItem(storeKey[kind],JSON.stringify(ids));return true}catch{return false}};
 const save=id=>{const ids=get('saved'),on=!ids.includes(id);return put('saved',on?[id,...ids]:ids.filter(x=>x!==id))?on:null};
 const visit=id=>put('recent',[id,...get('recent').filter(x=>x!==id)].slice(0,12));
 const title=p=>{const raw=p.title.replace(/^Sunsiraj Leather Company\s*[-–—:]*\s*/i,'');return raw.split(/\s[–—|]\s|,|\s-\s/)[0].trim()||p.title};
 const url=p=>'/product.html?id='+encodeURIComponent(p.id);
 const money=(p,v=p.price)=>new Intl.NumberFormat('en-US',{style:'currency',currency:p.currency}).format(Number(v));
 const photo=(u,size='600x600')=>u.replace('il_fullxfull.','il_'+size+'.');
 const image=(u,alt,size='600x600',lazy=true)=>{const i=node('img');i.src=photo(u,size);i.alt=alt;i.loading=lazy?'lazy':'eager';i.decoding='async';i.onerror=()=>{if(i.getAttribute('src')!==u)i.src=u;else{i.onerror=null;i.alt='Photo unavailable — view original listing'}};return i};
 const price=p=>{const e=node('div',null,'price-line');e.append(node('strong',money(p)));if(Number(p.original)>Number(p.price))e.append(node('s',money(p,p.original)));return e};
 const link=(p,label,cls)=>{const a=node('a',label,cls);a.href=url(p);return a};
 const wish=(p,changed)=>{const b=node('button','♡','wish-button');b.type='button';const refresh=()=>{const on=get('saved').includes(p.id);b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',String(on));b.setAttribute('aria-label',(on?'Remove from':'Save to')+' wishlist: '+title(p))};refresh();b.onclick=()=>{const on=save(p.id);refresh();changed?.(on)};return b};
 const variant=(p,regex)=>(p.variants||[]).filter(v=>regex.test(v.name)).flatMap(v=>values(v.values));
 const tags=p=>values(p.productType).map(t=>t.toLowerCase());
 const match=(p,term)=>[p.title,p.productType,p.materials].join(' ').replaceAll('_',' ').toLowerCase().includes(term.toLowerCase());
 const related=(p,products)=>{const t=new Set(tags(p)),m=new Set(values(p.materials).map(x=>x.toLowerCase()));return products.filter(x=>x.id!==p.id).map(x=>({x,score:tags(x).filter(y=>t.has(y)).length*4+values(x.materials).filter(y=>m.has(y.toLowerCase())).length})).filter(y=>y.score>0).sort((a,b)=>b.score-a.score).slice(0,4).map(y=>y.x)};
 const card=(p,{quick,changed,compact=false}={})=>{const c=node('article',null,'product etsy-product luxe-piece');const media=node('div',null,'piece-media');const a=link(p,null,'product-photo');a.setAttribute('aria-label','View '+title(p));a.append(image(p.images[0],p.title));if(p.images[1]){const alt=image(p.images[1],'');alt.className='piece-second';alt.setAttribute('aria-hidden','true');a.append(alt)}media.append(a,wish(p,changed));if(Number(p.original)>Number(p.price)){const sale=node('span','Sale','sale-label');media.append(sale)}if(quick&&!compact){const q=node('button','Quick view','quick-view');q.type='button';q.onclick=()=>quick(p);media.append(q)}const details=node('div',null,'product-info');details.append(link(p,title(p),'piece-name'),price(p),link(p,'Explore piece  ↗','piece-link'));c.append(media,details);return c};
 return {node,values,get,save,visit,title,url,money,photo,image,price,link,wish,variant,match,related,card};
})();
