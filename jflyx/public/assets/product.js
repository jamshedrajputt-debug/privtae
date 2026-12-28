'use strict';
const C=window.JFlexCollection,$=s=>document.querySelector(s),E=C.node;
let piece,products=[],index=0,captured='';
const zoom=$('#photo-dialog');
function photos(n){
 index=(n+piece.images.length)%piece.images.length;
 const u=piece.images[index],alt=piece.title+' — photograph '+(index+1);
 const displayImage=C.image(u,alt,matchMedia('(max-width: 800px)').matches?'600x600':'fullxfull',false);if(matchMedia('(max-width: 800px)').matches)displayImage.srcset=C.photo(u,'600x600')+' 1x, '+u+' 2x';displayImage.addEventListener('error',()=>{displayImage.removeAttribute('srcset')},{once:true});$('#zoom-photo').replaceChildren(displayImage);
 $('#photo-count').textContent=(index+1)+' / '+piece.images.length;
 $('#detail-thumbs').querySelectorAll('button').forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===index))});
 if(zoom.open){$('#large-photo').replaceChildren(C.image(u,alt,'fullxfull',false));$('#zoom-count').textContent=(index+1)+' / '+piece.images.length}
}
function showZoom(){zoom.showModal();photos(index)}
function fillCards(section,grid,list){$(section).hidden=!list.length;$(grid).replaceChildren(...list.map(p=>C.card(p,{compact:true,changed:on=>{$('#action-status').textContent=on===null?'Wishlist unavailable on this browser.':on?'Piece saved to '+C.mode()+'.':'Piece removed from wishlist.'}})))}
function display(){
 const p=piece,title=C.title(p);document.title=title+' | J.FLEX LEATHER';$('#crumb').textContent=title;$('#piece-title').textContent=title;
 $('#piece-price').append(C.price(p));$('#price-note').textContent='USD · Etsy price snapshot'+(captured?' · '+captured:'');
 const thumbs=$('#detail-thumbs');p.images.forEach((u,i)=>{const b=E('button');b.type='button';b.setAttribute('aria-label','Show photo '+(i+1));b.append(C.image(u,'','300x300'));b.onclick=()=>photos(i);thumbs.append(b)});
 for(const id of ['#prev-photo','#next-photo','#zoom-prev','#zoom-next'])$(id).hidden=p.images.length===1;
 $('#prev-photo').onclick=()=>photos(index-1);$('#next-photo').onclick=()=>photos(index+1);$('#zoom-prev').onclick=()=>photos(index-1);$('#zoom-next').onclick=()=>photos(index+1);
 $('#zoom-photo').onclick=showZoom;$('#enlarge-photo').onclick=showZoom;$('#close-photo').onclick=()=>zoom.close();zoom.onclick=e=>{if(e.target===zoom)zoom.close()};zoom.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();photos(index+(e.key==='ArrowRight'?1:-1))}});
 photos(0);
 let startX,startY;const photoArea=$('#zoom-photo');photoArea.addEventListener('touchstart',e=>{startX=e.touches[0].clientX;startY=e.touches[0].clientY},{passive:true});photoArea.addEventListener('touchend',e=>{if(startX===undefined)return;const dx=e.changedTouches[0].clientX-startX,dy=e.changedTouches[0].clientY-startY;if(Math.abs(dx)>55&&Math.abs(dx)>Math.abs(dy)){photos(index+(dx<0?1:-1));e.preventDefault()}startX=undefined},{passive:false});
 photoArea.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();photos(index+(e.key==='ArrowRight'?1:-1))}});

 const selected=C.options(p,$('#piece-options'));
 $('#buy-piece').href=p.url;
 const wish=C.wish(p,on=>{$('#action-status').textContent=on===null?'Wishlist unavailable on this browser.':on?'Saved to '+C.mode()+'.':'Removed from your wishlist.'});wish.classList.add('detail-wish');$('#save-piece').append(wish);
 $('#share-piece').onclick=async()=>{try{if(navigator.share){await navigator.share({title,url:location.href});$('#action-status').textContent='Link shared. This is a preview page, not a published storefront.'}else if(navigator.clipboard){await navigator.clipboard.writeText(location.href);$('#action-status').textContent='Link copied. This is a preview page, not a published storefront.'}else throw Error()}catch(e){if(e.name==='AbortError')return;$('#action-status').replaceChildren(E('span','Copy this private preview link: '));const a=E('input');a.readOnly=true;a.value=location.href;a.setAttribute('aria-label','Product link');$('#action-status').append(a);a.select()}};
 $('#piece-materials').textContent=p.materials?'Listed materials: '+C.values(p.materials).join(', '):'Materials: refer to original listing.';
 $('#original-title').textContent='Original listing title: '+p.title;C.describe(p,$('#piece-description'));
 $('#custom-piece').onclick=()=>{try{sessionStorage.setItem('jflex-custom-brief','Custom sizing enquiry: '+p.title+'\nEtsy listing: '+p.id+'\n'+Array.from(selected,([k,v])=>k+': '+v).join('\n'))}catch{}};
 const recent=C.get('recent').filter(id=>id!==p.id).map(id=>products.find(x=>x.id===id)).filter(Boolean).slice(0,4);C.visit(p.id);
 fillCards('#related-view','#related-grid',C.related(p,products));fillCards('#product-recent','#product-recent-grid',recent);
 $('#product-loading').hidden=true;$('#product-detail').hidden=false;
}
async function loadPiece(){
 try{await C.init();const r=await fetch('/api/catalogue');if(!r.ok)throw Error('Unavailable');const data=await r.json();products=data.state==='etsy'?data.products:[];captured=data.captured;piece=products.find(p=>p.id===new URLSearchParams(location.search).get('id'));if(!piece||!Array.isArray(piece.images)||!piece.images.length){$('#product-loading').textContent='This piece is not available in the current catalogue.';return}display()}catch{$('#product-loading').textContent='The catalogue could not be loaded. Please return to the collection and try again.'}
}
loadPiece();
