'use strict';
// Original, accessible editorial motion. No fabricated footage, sales or stock claims.
(()=>{
 const reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const notice=document.querySelector('#announcement-text'),toggle=document.querySelector('#announcement-toggle');
 const messages=['J.FLEX LEATHER · THE ART OF INDIVIDUAL EXPRESSION','LEATHER & PVC · EXPLORE THE COLLECTION','CUSTOM ATELIER · SHARE YOUR DESIGN BRIEF'];
 let n=0,paused=reduce.matches,interval;
 function sync(){clearInterval(interval);toggle.textContent=paused?'Play':'Pause';toggle.setAttribute('aria-label',(paused?'Play':'Pause')+' announcement rotation');toggle.setAttribute('aria-pressed',String(paused));if(!paused)interval=setInterval(()=>{if(document.hidden)return;n=(n+1)%messages.length;notice.textContent=messages[n]},5500)}
 if(notice&&toggle){toggle.onclick=()=>{paused=!paused;sync()};reduce.addEventListener('change',e=>{if(e.matches){paused=true;sync()}});sync()}
})();
(()=>{
 const slides=[...document.querySelectorAll('[data-look-slide]')],previous=document.querySelector('#look-prev'),next=document.querySelector('#look-next'),play=document.querySelector('#look-play'),position=document.querySelector('#look-position');
 if(!slides.length)return;
 let index=0,playing=false,clock;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const jumps=[...document.querySelectorAll('[data-look-jump]')];function render(){slides.forEach((slide,i)=>slide.hidden=i!==index);jumps.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));position.textContent=(index+1)+' / '+slides.length+' · '+slides[index].querySelector('h3').textContent}
 function stop(){clearInterval(clock);playing=false;play.textContent='Play slideshow';play.setAttribute('aria-pressed','false')}
 function go(delta){index=(index+delta+slides.length)%slides.length;render()}
 previous.onclick=()=>{stop();go(-1)};next.onclick=()=>{stop();go(1)};
 jumps.forEach((button,i)=>button.onclick=()=>{stop();index=i;render()});
 const area=document.querySelector('#lookbook-slides');let touch;
 area.addEventListener('touchstart',e=>{touch=[e.touches[0].clientX,e.touches[0].clientY]},{passive:true});
 area.addEventListener('touchend',e=>{if(!touch)return;const dx=e.changedTouches[0].clientX-touch[0],dy=e.changedTouches[0].clientY-touch[1];touch=null;if(Math.abs(dx)>65&&Math.abs(dx)>Math.abs(dy)*1.4){stop();go(dx<0?1:-1)}},{passive:true});
 area.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();stop();go(e.key==='ArrowRight'?1:-1);jumps[index]?.focus()}});
 play.onclick=()=>{if(playing){stop();return}playing=true;play.textContent='Pause slideshow';play.setAttribute('aria-pressed','true');clock=setInterval(()=>{if(!document.hidden)go(1)},4500)};
 document.querySelector('#lookbook').addEventListener('focusin',e=>{if(e.target.closest('.look-slide')&&playing)stop()});
 reduced.addEventListener('change',e=>{if(e.matches)stop()});render();
})();

// Subtle entrance motion only when visible. All content remains available without JavaScript.
(()=>{if(matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver' in window))return;const targets=document.querySelectorAll('.collection-section .section-head,.shop .section-head,.lookbook .section-head,.house-editorial h2,.atelier-story,.founders>div:last-child,.studio>div:first-child,.contact-section>div:first-child');const observer=new IntersectionObserver(entries=>{for(const e of entries)if(e.isIntersecting){e.target.classList.add('editorial-enter');observer.unobserve(e.target)}},{threshold:.12});targets.forEach(el=>observer.observe(el))})();
