'use strict';
(() => {
  if (document.body.hasAttribute('data-view')) return;
  const modal=document.getElementById('v55-film-dialog'), player=document.getElementById('v55-player');
  const films=[
    ['/assets/J_Flex_20_Second_Cinematic_Leather_Ad.mp4','/assets/campaign-web-v40.mp4','/assets/campaign-description.vtt','The J.FLEX campaign film'],
    ['/assets/jflex-web.mp4','/assets/jflex-web.mp4','/assets/hero-description.vtt','J.FLEX in motion'],
    ['/assets/leather%20Jacket%20Ad%20_%20Made%20with%20AI%F0%9F%A4%96%F0%9F%94%A5%20%23leatherjacket%20%20%23ai%20%23fashion%20%23womensclothing%20%23jacket%20%23ads_1080p.mp4','/assets/editorial-web-v40.mp4','/assets/editorial-description.vtt','The J.FLEX jacket edit']
  ];
  const preview=document.querySelector('.v55-film-preview');
  if(preview && !matchMedia('(prefers-reduced-motion: reduce)').matches){
    const video=document.createElement('video');
    video.autoplay=true;video.muted=true;video.defaultMuted=true;video.playsInline=true;video.loop=false;video.preload='metadata';
    video.setAttribute('aria-hidden','true');video.poster='/assets/v55-film.webp';
    let current=0;
    const start=()=>{video.src=films[current][matchMedia('(max-width:720px)').matches?1:0];video.play().catch(()=>{});};
    video.addEventListener('ended',()=>{current=(current+1)%films.length;start();});
    preview.prepend(video);
    const pause=document.createElement('button');pause.type='button';pause.className='v56-pause';pause.textContent='Pause film';
    preview.after(pause);pause.addEventListener('click',()=>{if(video.paused){video.play().catch(()=>{});pause.textContent='Pause film';}else{video.pause();pause.textContent='Play film';}});
    modal.addEventListener('close',()=>{if(pause.textContent==='Pause film')video.play().catch(()=>{});});
    let started=false,visible=false,userPaused=false;
    pause.addEventListener('click',()=>{userPaused=pause.textContent==='Play film';});
    const syncPlayback=()=>{if(!visible||document.hidden||modal.open||userPaused){video.pause();return;}if(!started){started=true;start();}else video.play().catch(()=>{});};
    if('IntersectionObserver' in window){new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;syncPlayback();},{threshold:.15}).observe(preview);}else{visible=true;syncPlayback();}
    document.addEventListener('visibilitychange',syncPlayback);
    modal.addEventListener('close',syncPlayback);
    preview.addEventListener('click',()=>video.pause());
  }
  const heroPanel=document.querySelector('.v55-wine-model');
  if(heroPanel && !matchMedia('(prefers-reduced-motion: reduce)').matches){
    const heroVideo=document.createElement('video');
    heroVideo.className='v57-hero-film';heroVideo.autoplay=true;heroVideo.muted=true;heroVideo.defaultMuted=true;heroVideo.loop=true;heroVideo.playsInline=true;
    heroVideo.setAttribute('muted','');heroVideo.setAttribute('playsinline','');
    heroVideo.setAttribute('aria-label','J.FLEX jacket fashion campaign');
    heroVideo.poster='/assets/v55-wine.webp';heroVideo.preload='metadata';heroVideo.src=matchMedia('(max-width:720px)').matches?films[2][1]:films[2][0];
    heroPanel.replaceChildren(heroVideo);
    const control=document.createElement('button');control.type='button';control.className='v58-hero-pause';control.textContent='Pause';control.setAttribute('aria-label','Pause hero film');heroPanel.append(control);
    let pausedByUser=false,visible=true;
    const syncHero=()=>{if(!visible||document.hidden||modal.open||pausedByUser){heroVideo.pause();return;}heroVideo.play().catch(()=>{control.textContent='Play';control.setAttribute('aria-label','Play hero film');});};
    control.addEventListener('click',()=>{pausedByUser=!heroVideo.paused;control.textContent=pausedByUser?'Play':'Pause';control.setAttribute('aria-label',pausedByUser?'Play hero film':'Pause hero film');syncHero();});
    if('IntersectionObserver' in window)new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;syncHero();},{threshold:.1}).observe(heroPanel);
    document.addEventListener('visibilitychange',syncHero);modal.addEventListener('close',syncHero);modal.addEventListener('click',syncHero);syncHero();
  }
  let trigger=null;
  function playFilm(index,source){
    const film=films[index];if(!film)return;
    if(!modal.open){trigger=source;modal.showModal();document.querySelectorAll('.v55-editorial video').forEach(v=>v.pause());}
    const old=player.querySelector('video');if(old){old.pause();old.removeAttribute('src');old.load();}
    const video=document.createElement('video');video.controls=true;video.muted=true;video.playsInline=true;video.preload='metadata';video.setAttribute('aria-label',film[3]);
    video.src=matchMedia('(max-width:720px)').matches?film[1]:film[0];
    const track=document.createElement('track');track.kind='descriptions';track.src=film[2];track.srclang='en';track.label='English visual description';video.append(track);
    player.replaceChildren(video);document.getElementById('v55-film-heading').textContent=film[3];
    modal.querySelectorAll('[data-v55-film]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.v55Film)===index)));
    video.play().catch(()=>{});
  }
  document.querySelectorAll('[data-v55-film]').forEach(b=>b.addEventListener('click',()=>playFilm(Number(b.dataset.v55Film),b)));
  document.getElementById('v55-film-close').addEventListener('click',()=>modal.close());
  modal.addEventListener('close',()=>{const video=player.querySelector('video');if(video){video.pause();video.removeAttribute('src');video.load();}player.replaceChildren();trigger?.focus();});
  const original=document.getElementById('bag-count'), count=document.getElementById('v55-bag-count');
  const sync=()=>{count.textContent=original.textContent;count.setAttribute('aria-label',original.textContent+' items in shopping bag');};sync();new MutationObserver(sync).observe(original,{childList:true,subtree:true,characterData:true});
  const form=document.getElementById('v55-news-form'), status=form.querySelector('[role=status]');
  form.addEventListener('submit',async e=>{
    e.preventDefault();const button=form.querySelector('button[type=submit]');button.disabled=true;status.textContent='Sending your request…';
    try{const response=await fetch('/api/enquiry',{method:'POST',headers:{'Content-Type':'application/json','X-MJ-Request':'1'},body:JSON.stringify({name:'Newsletter subscriber',email:form.elements.email.value,service:'Atelier newsletter',message:'I agree to receive J.FLEX LEATHER collection and launch updates.',consent:form.elements.consent.checked})});const data=await response.json();if(!response.ok)throw new Error(data.error||'Request unavailable');status.textContent='Your request has been received. Thank you.';form.reset();}
    catch(err){status.textContent=err.message||'Please try again.';}finally{button.disabled=false;}
  });
})();
