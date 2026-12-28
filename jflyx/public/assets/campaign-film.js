'use strict';
// Campaigns stay muted and only load when the viewer approaches them.
(()=>{
 const motion=matchMedia('(prefers-reduced-motion: reduce)');
 const connection=navigator.connection;const conserve=()=>!!connection?.saveData||['slow-2g','2g'].includes(connection?.effectiveType);
 const hero=document.querySelector('.signature-film');
 const entries=[
  [hero,document.querySelector('.signature-film-toggle')],
  [document.querySelector('.v8-film-embed video'),document.querySelector('.v8-film-pause')],
  [document.querySelector('.editorial-full-film video'),document.querySelector('.editorial-film-pause')]
 ];
 for(const [video,button] of entries){
  if(!video||!button)continue;
  const isHero=video===hero;
  if(isHero&&document.body.hasAttribute('data-view'))continue;
  let loaded=false,visible=false,userPaused=false,manual=false,originalFallback=false,mobileSource=null;
  video.autoplay=false;video.muted=true;
  const sync=()=>{
   button.hidden=false;
   button.textContent=video.paused?'Play film':'Pause film';
   button.setAttribute('aria-label',(video.paused?'Play':'Pause')+' '+(isHero?'hero campaign':'editorial campaign')+' film');
  };
  const start=()=>{
   if(!loaded){
    if(video.dataset.src)video.src=video.dataset.src;
    for(const source of video.querySelectorAll('source[data-src]')){
     const small=source.dataset.mobileSrc&&(matchMedia('(max-width: 800px)').matches||connection?.effectiveType==='3g');
     source.src=small?source.dataset.mobileSrc:source.dataset.src;
     if(small)mobileSource=source;
    }
    loaded=true;video.load();
   }
   video.play().catch(sync);
  };
  const update=()=>{
   if(visible&&!document.hidden&&!userPaused&&((!motion.matches&&!conserve())||manual))start();
   else video.pause();
  };
  video.addEventListener('playing',()=>{if(isHero)video.classList.add('is-playing');sync()});
  video.addEventListener('pause',sync);
  const fallback=()=>{if(mobileSource&&!originalFallback){originalFallback=true;video.src=mobileSource.dataset.src;video.load();if(visible&&!document.hidden&&!userPaused)video.play().catch(sync);return}if(isHero)video.classList.remove('is-playing');sync()};
  video.addEventListener('error',fallback);
  for(const source of video.querySelectorAll('source[data-mobile-src]'))source.addEventListener('error',fallback);
  button.addEventListener('click',()=>{
   if(!video.paused){userPaused=true;video.pause()}
   else{visible=true;manual=true;userPaused=false;start()}
  });
  sync();
  if('IntersectionObserver' in window){
   new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;update()},{threshold:0.05}).observe(video);
  }else{visible=!!video.getClientRects().length;update()}
  document.addEventListener('visibilitychange',update);
  motion.addEventListener('change',()=>{manual=false;update()});connection?.addEventListener?.('change',update);
 }
})();
