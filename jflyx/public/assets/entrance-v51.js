'use strict';
// Remember entrance completion on this browser; storage failure leaves the link usable.
const entranceKey = 'jflex-entrance-seen';
const storefront = '/index.html' + location.search + location.hash;
let seen = false;
try { seen = localStorage.getItem(entranceKey) === '1'; } catch (_) {}
if (location.hash.length > 1 || seen) {
  location.replace('/index.html' + location.search + location.hash);
} else {
  const shop = document.querySelector('.shop');
  if (shop) {
    shop.href = storefront;
    shop.addEventListener('click', () => {
      try { localStorage.setItem(entranceKey, '1'); } catch (_) {}
    });
  }
}
