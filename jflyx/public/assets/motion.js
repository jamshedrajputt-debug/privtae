'use strict';
// V44: editorial page/section entrances. Never animate individual product alternate photos.
(()=>{
 const reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const root=document.querySelector('main');
 if(!root||reduce.matches||!('IntersectionObserver' in window))return;
 const rules=[
  ['#home','hero'],
  ['.signature-copy > :not(.signature-film-toggle)','hero-text'],
  ['.signature-category-image,.v8-gallery-photo,.signature-story-photo,.signature-journal-photo,.v40-atelier-photo,.look-primary,.look-side > img,.v8-film-embed,.editorial-full-film > video,.story-layout > img,.story-layout > picture,.detail-image,.piece-media .product-photo','frame'],
  ['.signature-heading h2,.section-head :is(h1,h2),.info-heading h1,.account-hero h1,.v8-film-header h2,.editorial-film-caption h2,.detail-info h1,.detail-recommendations > h2,.signature-story-copy h2,.signature-journal h2,.look-note h3,.atelier-story :is(h1,h2),.founders :is(h1,h2),.studio :is(h1,h2),.contact-section :is(h1,h2),.house-editorial :is(h1,h2),.v8-concierge-strip :is(h1,h2),.info-shell :is(h1,h2),.account-section :is(h1,h2)','heading'],
  ['.signature-heading p,.signature-heading .signature-link,.section-head p,.section-head .signature-link,.info-heading p,.account-hero p,.v8-film-header p,.editorial-film-caption p,.signature-story-copy > p,.signature-story-copy > a,.signature-journal p,.look-note > p,.look-note > a,.atelier-story > p,.studio > div:first-child > p,.contact-section > div:first-child > p,.detail-info .price-line,.signature-category-name,.v8-gallery-card > :not(.v8-gallery-photo),.signature-category-links > a,.luxe-piece .product-info','copy']
 ];
 const selector=rules.map(r=>r[0]).join(',');
 let sequence=0;
 const tokens=new WeakMap();
 const stopIntro=()=>document.body.classList.remove('v44-page-intro');
 const finish=el=>{el.dataset.v44Run='done';observer.unobserve(el)};
 const observer=new IntersectionObserver(entries=>{
  for(const entry of entries){
   const el=entry.target;
   if(!entry.isIntersecting||entry.intersectionRatio<=0||el.dataset.v44Run!=='waiting')continue;
   observer.unobserve(el);
   if(reduce.matches||el.matches(':focus-within')){finish(el);continue}
   el.dataset.v44Run='on';
   const token=Symbol();tokens.set(el,token);
   // CSS animationend normally clears the effect; this fallback also covers interrupted animations.
   setTimeout(()=>{if(tokens.get(el)===token&&el.dataset.v44Run==='on')finish(el)},1750);
  }
 },{threshold:.04});
 function register(el){
  if(!root.contains(el)||el.dataset.v44Motion)return;
  const rule=rules.find(([s])=>el.matches(s));if(!rule)return;
  const order=[...el.parentElement.children].filter(n=>n.matches(selector)).indexOf(el);
  let kind=rule[1],delay=0;
  if(kind==='frame'){
   const card=el.closest('.signature-category,.v8-gallery-card,.luxe-piece');
   const index=card?[...card.parentElement.children].indexOf(card):sequence++;
   kind=['frame-left','frame-right','frame-top'][Math.max(index,0)%3];
   delay=Math.max(index,0)%3;
  }else if(kind==='heading'){
   kind='text-down';delay=0;
  }else if(kind==='hero-text'){
   kind=['text-down','text-left','text-right','text-up'][Math.max(order,0)%4];
   delay=Math.min(Math.max(order,0),3);
  }else if(kind==='copy'){
   kind=order%2===0?'text-left':'text-right';delay=Math.min(Math.max(order+1,1),3);
  }
  el.dataset.v44Motion=kind;el.dataset.v44Delay=String(delay);
  el.dataset.v44Run='waiting';observer.observe(el);
 }
 function scan(node){
  if(node.nodeType!==1)return;
  if(node.matches(selector))register(node);
  node.querySelectorAll(selector).forEach(register);
 }
 root.addEventListener('animationend',event=>{
  if(event.animationName.startsWith('maison-')&&event.target.dataset.v44Run==='on')finish(event.target);
 });
 // User interaction takes priority over motion; do not change focus or scroll.
 document.addEventListener('focusin',event=>{
  stopIntro();
  let el=event.target;
  while(el&&el!==root){if(el.dataset?.v44Run==='on'||el.dataset?.v44Run==='waiting')finish(el);el=el.parentElement}
 },true);
 document.addEventListener('pointerdown',stopIntro,{once:true,capture:true});
 scan(root);
 const mutations=new MutationObserver(records=>{
  for(const record of records){
   if(record.type==='childList'){record.addedNodes.forEach(scan);continue}
   // A deliberately selected lookbook slide can replay when it becomes visible.
   const slide=record.target;
   if(slide.matches('[data-look-slide]')&&!slide.hidden){
    slide.querySelectorAll('[data-v44-motion]').forEach(el=>{
     observer.unobserve(el);tokens.delete(el);el.dataset.v44Run='waiting';observer.observe(el);
    });
   }
  }
 });
 mutations.observe(root,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});
 if(!document.hidden&&!document.activeElement.matches('input,textarea,button,a')){
  document.body.classList.add('v44-page-intro');setTimeout(stopIntro,850);
 }
 reduce.addEventListener('change',event=>{
  if(!event.matches)return;stopIntro();observer.disconnect();mutations.disconnect();
  root.querySelectorAll('[data-v44-run]').forEach(el=>el.dataset.v44Run='done');
 });
})();
