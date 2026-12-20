'use strict';
const C=window.JFlexCollection,$=s=>document.querySelector(s),E=C.node;
let piece,products=[],index=0,captured='';
const zoom=$('#photo-dialog');
function photos(n){
 index=(n+piece.images.length)%piece.images.length;
 const u=piece.images[index],alt=piece.title+' — photograph '+(index+1);
 $('#zoom-photo').replaceChildren(C.image(u,alt,'fullxfull',false));
 $('#photo-count').textContent=(index+1)+' / '+piece.images.length;
 $('#detail-thumbs').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
 if(zoom.open){$('#large-photo').replaceChildren(C.image(u,alt,'fullxfull',false));$('#zoom-count').textContent=(index+1)+' / '+piece.images.length}
}
function showZoom(){zoom.showModal();photos(index)}
function fillCards(section,grid,list){$(section).hidden=!list.length;$(grid).replaceChildren(...list.map(p=>C.card(p,{compact:true,changed:on=>{$('#action-status').textContent=on===null?'Wishlist unavailable on this browser.':on?'Piece saved to this browser.':'Piece removed from wishlist.'}})))}
function display(){
 const p=piece,title=C.title(p);document.title=title+' | J.FLEX LEATHER';$('#crumb').textContent=title;$('#piece-title').textContent=title;
 $('#piece-price').append(C.price(p));$('#price-note').textContent='USD · Etsy listing snapshot'+(captured?' · '+captured:'');
 const thumbs=$('#detail-thumbs');p.images.forEach((u,i)=>{const b=E('button');b.type='button';b.setAttribute('aria-label','Show photo '+(i+1));b.append(C.image(u,'','300x300'));b.onclick=()=>photos(i);thumbs.append(b)});
 for(const id of ['#prev-photo','#next-photo','#zoom-prev','#zoom-next'])$(id).hidden=p.images.length===1;
 $('#prev-photo').onclick=()=>photos(index-1);$('#next-photo').onclick=()=>photos(index+1);$('#zoom-prev').onclick=()=>photos(index-1);$('#zoom-next').onclick=()=>photos(index+1);
 $('#zoom-photo').onclick=showZoom;$('#close-photo').onclick=()=>zoom.close();zoom.onclick=e=>{if(e.target===zoom)zoom.close()};zoom.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')photos(index-1);if(e.key==='ArrowRight')photos(index+1)});
 photos(0);
 const selected=new Map(); const summary=E('p','Select your preferred listed options.','selection-summary'); summary.setAttribute('role','status');
 for(const v of p.variants||[]){const box=E('div',null,'variant-display');box.append(E('h3',v.name));const options=E('ul',null,'variant-values');for(const val of C.values(v.values)){const li=E('li'),b=E('button',val,'variant-choice');b.type='button';b.setAttribute('aria-pressed','false');b.onclick=()=>{selected.set(v.name,val);options.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));summary.textContent=Array.from(selected,([k,v])=>k+': '+v).join(' · ')};li.append(b);options.append(li)}box.append(options);$('#piece-options').append(box)}
 $('#piece-options').append(summary);$('#buy-piece').href=p.url;$('#buy-piece').addEventListener('click',e=>{if((p.variants||[]).some(v=>C.values(v.values).length&&!selected.has(v.name))){e.preventDefault();summary.textContent='Please select each listed option first.';summary.scrollIntoView({block:'center'});return}summary.textContent='Confirm your selected options and final price again on Etsy.'});
 const wish=C.wish(p,on=>{$('#action-status').textContent=on===null?'Wishlist unavailable on this browser.':on?'Saved in your wishlist on this browser.':'Removed from your wishlist.'});wish.classList.add('detail-wish');$('#save-piece').append(wish,E('span','Wishlist'));
 $('#share-piece').onclick=async()=>{try{if(navigator.share){await navigator.share({title,url:location.href});$('#action-status').textContent='Link shared. Recipients need preview access.'}else if(navigator.clipboard){await navigator.clipboard.writeText(location.href);$('#action-status').textContent='Link copied. Recipients need preview access.'}else throw Error()}catch(e){if(e.name==='AbortError')return;$('#action-status').replaceChildren(E('span','Copy this private preview link: '));const a=E('input');a.readOnly=true;a.value=location.href;a.setAttribute('aria-label','Product link');$('#action-status').append(a);a.select()}};
 $('#piece-materials').textContent=p.materials?'Listed materials: '+C.values(p.materials).join(', '):'Materials: refer to original listing.';
 $('#original-title').textContent='Original listing title: '+p.title;$('#piece-description').textContent=p.description;
 $('#custom-piece').onclick=()=>{try{sessionStorage.setItem('jflex-custom-brief','Custom sizing enquiry: '+p.title+'\nEtsy listing: '+p.id+'\n'+Array.from(selected,([k,v])=>k+': '+v).join('\n'))}catch{}};
 const recent=C.get('recent').filter(id=>id!==p.id).map(id=>products.find(x=>x.id===id)).filter(Boolean).slice(0,4);C.visit(p.id);
 fillCards('#related-view','#related-grid',C.related(p,products));fillCards('#product-recent','#product-recent-grid',recent);
 $('#product-loading').hidden=true;$('#product-detail').hidden=false;
}
async function loadPiece(){
 try{const r=await fetch('/api/catalogue');if(!r.ok)throw Error('Unavailable');const data=await r.json();products=data.state==='etsy'?data.products:[];captured=data.captured;piece=products.find(p=>p.id===new URLSearchParams(location.search).get('id'));if(!piece){$('#product-loading').textContent='This piece is not available in the current catalogue.';return}display()}catch{$('#product-loading').textContent='The catalogue could not be loaded. Please return to the collection and try again.'}
}
loadPiece();
