(() => {
  'use strict';
  const $ = (selector, scope=document) => scope.querySelector(selector);
  const $$ = (selector, scope=document) => Array.from(scope.querySelectorAll(selector));
  const PHONE = '447727387011'; // Supplied contact; verify with website owner before deployment.

  const mobileToggle = $('.menu-toggle');
  const mobileNav = $('#mobile-nav');
  const closeMobile = () => {
    if (!mobileNav || !mobileToggle) return;
    mobileNav.hidden = true;
    mobileToggle.setAttribute('aria-expanded','false');
    mobileToggle.setAttribute('aria-label','Open navigation');
    const icon = mobileToggle.querySelector('use');
    if (icon) icon.setAttribute('href','#ico-menu');
  };
  mobileToggle?.addEventListener('click', () => {
    const open = mobileNav.hidden;
    mobileNav.hidden = !open;
    mobileToggle.setAttribute('aria-expanded', String(open));
    mobileToggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    const icon = mobileToggle.querySelector('use');
    if (icon) icon.setAttribute('href',open ? '#ico-close' : '#ico-menu');
  });
  $$('.mobile-nav a').forEach(link => link.addEventListener('click',closeMobile));
  document.addEventListener('click', event => {
    if (mobileNav && !mobileNav.hidden && !event.target.closest('.site-header')) closeMobile();
  });
  $$('.submenu-toggle').forEach(toggle => {
    toggle.addEventListener('click', () => {
      const parent = toggle.closest('.nav-has-submenu');
      const open = parent.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      closeMobile();
      $$('.nav-has-submenu.open').forEach(node => {
        node.classList.remove('open');
        node.querySelector('.submenu-toggle')?.setAttribute('aria-expanded','false');
      });
    }
  });
  const year = $('#copyright-year');
  if (year) year.textContent = String(new Date().getFullYear());

  const concepts = {
    leather: {
      title: 'Luxury Leather Wear',
      description: 'A visual concept for a premium leather fashion eCommerce store. The design focuses on dramatic photography, clear navigation, balanced typography and confident product discovery.',
      tags: ['Shopify storefront','Fashion eCommerce','Art direction','Product layout']
    },
    bags: {
      title: 'Bags & Accessories',
      description: 'An accessories store concept exploring collection-led navigation, warm leather-inspired colours and a clean, elegant shopping experience.',
      tags: ['Accessories','Catalogue structure','Mobile-first','eCommerce']
    },
    fashion: {
      title: 'Fashion Collections',
      description: 'A contemporary fashion-theme concept with editorial image crops, simple calls to action and consistent visual hierarchy for clothing and seasonal collections.',
      tags: ['Fashion','Theme design','Editorial layout','Responsive design']
    }
  };
  const projectDialog = $('#project-dialog');
  let lastProjectTrigger = null;
  $$('[data-project]').forEach(button => {
    button.addEventListener('click', () => {
      const data = concepts[button.dataset.project];
      if (!data || !projectDialog) return;
      lastProjectTrigger = button;
      $('#project-dialog-title').textContent = data.title;
      $('#project-dialog-description').textContent = data.description;
      const tags = $('#project-dialog-tags');
      tags.replaceChildren();
      data.tags.forEach(item => {
        const tag = document.createElement('span');
        tag.textContent = item;
        tags.appendChild(tag);
      });
      projectDialog.showModal();
      projectDialog.querySelector('[data-close-dialog]')?.focus();
    });
  });
  projectDialog?.querySelector('[data-close-dialog]')?.addEventListener('click', () => projectDialog.close());
  projectDialog?.addEventListener('click', event => {
    if (event.target === projectDialog) projectDialog.close();
  });
  projectDialog?.addEventListener('close', () => lastProjectTrigger?.focus());

  const API_URL = 'https://ihetpirvwybpfszfhhgs.supabase.co/functions/v1/mj-public-api';
  const enquiryForm = $('[data-contact-form]');
  if (enquiryForm) {
    const params = new URLSearchParams(location.search);
    const selectedService = params.get('service');
    if (selectedService) {
      const field = enquiryForm.elements.namedItem('service');
      if (field && [...field.options].some(option => option.value === selectedService)) field.value = selectedService;
    }
    const status = $('#form-status');
    const submit = enquiryForm.querySelector('button[type="submit"]');
    const message = () => {
      const data = new FormData(enquiryForm);
      return [
        'Hello Muhammad Jamshed,', '', 'I would like to enquire about a digital project.', '',
        'Name: ' + (data.get('name') || ''),
        'Email: ' + (data.get('email') || ''),
        'Service: ' + (data.get('service') || ''),
        'Timeline: ' + (data.get('timeline') || ''),
        'Budget: ' + (data.get('budget') || ''),
        'Website: ' + (data.get('website') || 'Not supplied'), '',
        'Project details: ' + (data.get('message') || '')
      ].join('\n');
    };
    const whatsapp = () => {
      if (!enquiryForm.reportValidity()) return;
      const url = 'https://wa.me/' + PHONE + '?text=' + encodeURIComponent(message());
      const popup = window.open(url, '_blank', 'noopener,noreferrer');
      if (!popup && status) {
        status.replaceChildren('WhatsApp opened in another tab, or your browser blocked the window. ');
        const link = document.createElement('a');
        link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer';
        link.textContent = 'Open WhatsApp enquiry ↗';
        status.append(link);
      }
    };
    enquiryForm.addEventListener('submit', async event => {
      event.preventDefault();
      if (!enquiryForm.reportValidity()) return;
      if (submit?.disabled) return;
      const d = new FormData(enquiryForm);
      const body = {
        action:'enquiry',name:d.get('name'),email:d.get('email'),service:d.get('service'),
        timeline:d.get('timeline'),budget:d.get('budget'),website:d.get('website'),
        message:d.get('message'),honey:d.get('company_url'),consent:d.has('privacy_consent')
      };
      submit.disabled = true;
      submit.setAttribute('aria-busy','true');
      if (status) status.textContent = 'Sending your secure enquiry…';
      try {
        const controller = new AbortController();
        const timer = window.setTimeout(() => controller.abort(), 12000);
        let response;
        try {
          response = await fetch(API_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:controller.signal,mode:'cors'});
        } finally { clearTimeout(timer); }
        const result = await response.json().catch(() => ({}));
        if (!response.ok || !result.ok) throw new Error(result.error || 'Service temporarily unavailable');
        if (status) {
          status.replaceChildren();
          const strong = document.createElement('strong');
          strong.textContent = 'Enquiry received. Reference: ' + String(result.reference || 'Received');
          status.append(strong, document.createTextNode(' — keep this reference for your records.'));
        }
        enquiryForm.reset();
        window.mjTrack?.('enquiry_success');
      } catch (error) {
        if (status) status.replaceChildren();
        if (status) {
          const text = document.createElement('span');
          text.textContent = (error?.message || 'Enquiry service unavailable') + '. '; status.append(text);
          const alt = document.createElement('button'); alt.type='button'; alt.className='copy-enquiry'; alt.textContent='Use WhatsApp instead ↗'; alt.addEventListener('click',whatsapp);status.append(alt);
        }
      } finally {
        submit.disabled = false;submit.removeAttribute('aria-busy');
      }
    });
    $('[data-whatsapp-enquiry]')?.addEventListener('click', whatsapp);
    $('[data-copy-enquiry]')?.addEventListener('click', async () => {
      if (!enquiryForm.reportValidity()) return;
      try { await navigator.clipboard.writeText(message()); if (status) status.textContent='Enquiry copied. Paste it in WhatsApp or your preferred messaging app.'; }
      catch {if (status) status.textContent='Clipboard access is unavailable. Please use WhatsApp instead.';}
    });
  }

})();


/* Interactive example chart. Values are synthetic and never presented as live store data. */
(() => {
  const widget = document.querySelector('[data-commerce-chart]');
  if (!widget) return;
  const line = widget.querySelector('[data-commerce-line]');
  const fill = widget.querySelector('[data-commerce-fill]');
  const endpoint = widget.querySelector('[data-commerce-endpoint]');
  const heading = widget.querySelector('[data-commerce-chart-heading]');
  const chart = widget.querySelector('[data-commerce-svg]');
  const revenue = 'M0 118 C25 106 40 120 66 102 S109 88 132 101 S181 70 204 77 S241 88 270 59 S317 78 340 46 S379 56 408 32 S454 45 480 21 S503 23 520 12';
  const orders = 'M0 121 C26 108 42 97 68 110 S110 117 132 89 S174 98 204 88 S239 62 270 73 S314 92 340 63 S382 45 410 53 S455 39 482 29 S505 41 520 20';
  widget.querySelectorAll('[data-commerce-view]').forEach(button => {
    button.addEventListener('click', () => {
      const isOrders = button.dataset.commerceView === 'orders';
      widget.querySelectorAll('[data-commerce-view]').forEach(tab => tab.setAttribute('aria-pressed', String(tab === button)));
      const d = isOrders ? orders : revenue;
      line.setAttribute('d', d);
      fill.setAttribute('d', d + ' L520 142 L0 142 Z');
      endpoint.setAttribute('cy', isOrders ? '20' : '12');
      heading.textContent = isOrders ? 'Orders overview' : 'Revenue overview';
      chart.setAttribute('aria-label', isOrders ? 'Illustrative orders trend showing growth over 30 days' : 'Illustrative revenue trend showing growth over 30 days');
    });
  });
})();

/* Consent-first first-party analytics. No tracking calls are made before opt-in. */
(() => {
  'use strict';
  const API_URL = 'https://ihetpirvwybpfszfhhgs.supabase.co/functions/v1/mj-public-api';
  const STORE_KEY = 'mj_analytics_consent';
  let choice = null;
  try {choice = localStorage.getItem(STORE_KEY);} catch {}
  const page = location.pathname === '/' ? '/' : location.pathname;
  const allowed = /^\/(?:index\.html|about\.html|services\.html|portfolio\.html|blog\.html|contact\.html|privacy\.html|articles\/(?:strong-ecommerce-design|data-led-store-growth|shopify-launch-checklist)\.html)?$/.test(page);
  let session = null;
  function sessionId() {
    if (session) return session;
    try {session = sessionStorage.getItem('mj_session_id');} catch {}
    if (!session) {
      session = crypto.randomUUID?.() || '00000000-0000-4000-8000-000000000000';
      try { sessionStorage.setItem('mj_session_id',session); } catch {}
    }
    return session;
  }
  function record(event) {
    if(choice !== 'yes' || !allowed || !navigator.onLine) return;
    const data = JSON.stringify({action:'event',consent:true,event,page,session:sessionId()});
    fetch(API_URL,{method:'POST',mode:'cors',headers:{'Content-Type':'application/json'},body:data,keepalive:true}).catch(()=>{});
  }
  window.mjTrack = record;
  const banner = document.createElement('aside');banner.className='mj-consent';banner.setAttribute('role','region');banner.setAttribute('aria-label','Website privacy preferences');
  banner.innerHTML='<div class="mj-consent__copy"><strong>Privacy-conscious analytics</strong><p>Help improve the site with anonymous page and interaction insights. No advertising or form details are tracked. <a href="privacy.html">Privacy details</a>.</p></div><div class="mj-consent__actions"><button type="button" data-mj-consent="no">Decline</button><button type="button" data-mj-consent="yes">Allow analytics</button></div>';
  document.body.appendChild(banner);
  function display() { banner.hidden = choice === 'yes' || choice === 'no'; }
  display();
  banner.addEventListener('click',event=>{
    const btn=event.target.closest('[data-mj-consent]');if(!btn)return;
    choice=btn.dataset.mjConsent;
    try {localStorage.setItem(STORE_KEY,choice);}catch{}
    display();
    if(choice==='yes')record('page_view');
    else {try{sessionStorage.removeItem('mj_session_id');}catch{}session=null;}
  });
  document.querySelectorAll('[data-privacy-choices]').forEach(button=>button.addEventListener('click',()=>{choice=null;try{localStorage.removeItem(STORE_KEY);}catch{}display();banner.querySelector('button')?.focus();}));
  if(choice==='yes')record('page_view');
  document.addEventListener('click',event=>{
    if(event.target.closest('[data-project]'))record('portfolio_open');
    else if(event.target.closest('a[href*="wa.me/"]'))record('whatsapp_click');
    else if(event.target.closest('a[href*="contact.html"]'))record('consultation_click');
    else if(event.target.closest('a[href*="services.html"]'))record('services_click');
  },{passive:true});
})();

/* Demonstration-only counters; values describe real website features, not clients or revenue. */
(() => {
  const targets = document.querySelectorAll('[data-mj-counter]');
  if(!targets.length) return;
  if(!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    targets.forEach(el=>el.textContent=el.dataset.mjCounter);return;
  }
  const observer = new IntersectionObserver(entries=>entries.forEach(entry=>{
    if(!entry.isIntersecting)return;
    const el=entry.target,maximum=Number(el.dataset.mjCounter);
    if(!Number.isFinite(maximum))return;
    observer.unobserve(el);
    const start=performance.now(),duration=700;
    const frame=now=>{
      const t=Math.min((now-start)/duration,1);
      el.textContent=String(Math.round(maximum*(1-Math.pow(1-t,3)))).padStart(2,'0');
      if(t<1) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }),{threshold:.5});
  targets.forEach(el=>observer.observe(el));
})();
