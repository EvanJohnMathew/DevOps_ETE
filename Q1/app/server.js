// Cats vs Dogs voting app. No external dependencies: plain Node http module.
const http = require('http');
const os = require('os');

const PORT = process.env.PORT || 3000;
const VERSION = process.env.APP_VERSION || 'v1';
// Non-sensitive config (ConfigMap in Kubernetes)
const TITLE = process.env.APP_TITLE || 'Cats vs Dogs';
const THEME = process.env.THEME_COLOR || '#4a6fa5';
// Sensitive config (Secret in Kubernetes) - only presence is shown, never the value
const DB_USER = process.env.DB_USERNAME;
const DB_PASS = process.env.DB_PASSWORD;

const votes = { cats: 0, dogs: 0 };

function page() {
  const banner = VERSION === 'v1' ? '' :
    `<p class="new">New in ${VERSION}: live vote percentages!</p>`;
  const total = votes.cats + votes.dogs || 1;
  const pct = k => VERSION === 'v1' ? '' : ` (${Math.round(votes[k] * 100 / total)}%)`;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${TITLE}</title>
<style>body{font-family:Segoe UI,Arial;text-align:center;background:#f4f4f4;margin:0}
header{background:${THEME};color:#fff;padding:24px}h1{margin:0}
.box{display:inline-block;margin:30px;padding:30px 50px;background:#fff;border-radius:12px;box-shadow:0 2px 8px #0002}
button{font-size:22px;padding:12px 30px;margin:10px;border:0;border-radius:8px;background:${THEME};color:#fff;cursor:pointer}
.new{color:#c0392b;font-weight:bold}.meta{color:#555;font-size:14px}</style></head>
<body><header><h1>🐱 ${TITLE} 🐶</h1><div>Version ${VERSION}</div></header>${banner}
<div class="box"><h2>🐱 Cats: ${votes.cats}${pct('cats')}</h2><form method="POST" action="/vote/cats"><button>Vote Cats</button></form></div>
<div class="box"><h2>🐶 Dogs: ${votes.dogs}${pct('dogs')}</h2><form method="POST" action="/vote/dogs"><button>Vote Dogs</button></form></div>
<p class="meta">Served by pod: <b>${os.hostname()}</b> | DB credentials loaded from Secret: <b>${DB_USER && DB_PASS ? 'yes' : 'no'}</b></p>
<p class="meta">🚀 Built, tested and deployed automatically by the GitHub Actions CI/CD pipeline</p>
</body></html>`;
}

const server = http.createServer((req, res) => {
  if (req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify({ status: 'ok', version: VERSION, pod: os.hostname() }));
  }
  const m = req.method === 'POST' && req.url.match(/^\/vote\/(cats|dogs)$/);
  if (m) {
    votes[m[1]]++;
    res.writeHead(303, { Location: '/' });
    return res.end();
  }
  if (req.url === '/') {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    return res.end(page());
  }
  res.writeHead(404);
  res.end('Not found');
});

if (require.main === module) {
  server.listen(PORT, () => console.log(`Cats vs Dogs ${VERSION} listening on ${PORT}`));
  // Graceful shutdown: Kubernetes sends SIGTERM when replacing a pod during a rolling update
  process.on('SIGTERM', () => {
    console.log('SIGTERM received, shutting down');
    server.close(() => process.exit(0));
    server.closeIdleConnections();
  });
}
module.exports = server;
