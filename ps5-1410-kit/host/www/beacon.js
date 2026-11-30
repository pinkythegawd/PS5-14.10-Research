/* Beacon helper: synchronous XHR so the request leaves the renderer before a
   possible crash in the same call (same recipe as probes p446/p563). */
function beacon(marker, body) {
  try {
    var x = new XMLHttpRequest();
    var url = '/beacon/' + encodeURIComponent(marker) + '?t=' + Date.now();
    if (body !== undefined) {
      x.open('POST', url, false);
      x.setRequestHeader('Content-Type', 'text/plain');
      x.send(String(body));
    } else {
      x.open('GET', url, false);
      x.send(null);
    }
  } catch (e) {}
}
function log(msg) {
  var el = document.getElementById('log');
  if (el) el.textContent += msg + '\n';
  beacon('LOG', msg);
}
