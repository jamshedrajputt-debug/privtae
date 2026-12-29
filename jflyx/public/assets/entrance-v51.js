'use strict';
// Preserve pre-existing deep homepage anchors; no cookie, redirect loops, or JS gate.
if (location.hash && location.hash.length > 1) location.replace('/index.html' + location.search + location.hash);
