/* The app's bar of places (.places): a place is listed once it has something to show, and the one on screen is
 * marked. The same file in every HCW app that is plain HTML. */
(function () {
  'use strict';
  var links = Array.prototype.slice.call(document.querySelectorAll('.places a[href^="#"]'));
  var places = links.map(function (link) { return document.getElementById(link.getAttribute('href').slice(1)); });
  if (!links.length || places.indexOf(null) >= 0) return;

  function list() {
    links.forEach(function (link, i) { link.parentNode.hidden = places[i].hidden; });
    mark();
  }
  // The last place whose top has passed the upper third of the window; the last of all at the end of the page.
  function mark() {
    var shown = links.filter(function (link, i) { return !places[i].hidden; });
    var end = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2 && window.scrollY > 0;
    var open = shown[0];
    shown.forEach(function (link) {
      var top = places[links.indexOf(link)].getBoundingClientRect().top;
      if (end || top <= window.innerHeight / 3) open = link;
    });
    links.forEach(function (link) {
      if (link === open) link.setAttribute('aria-current', 'true'); else link.removeAttribute('aria-current');
    });
  }
  var watcher = new MutationObserver(list);
  places.forEach(function (place) { watcher.observe(place, { attributes: true, attributeFilter: ['hidden'] }); });
  window.addEventListener('scroll', mark, { passive: true });
  window.addEventListener('resize', mark);
  list();
})();
