'use strict';
(()=>{
 if(document.body.hasAttribute('data-view')||matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver' in window))return;
 const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(!entry.isIntersecting)continue;entry.target.classList.add('couture-enter');observer.unobserve(entry.target)}},{threshold:.14});
 document.querySelectorAll('[data-couture-reveal]').forEach(node=>observer.observe(node));
})();
