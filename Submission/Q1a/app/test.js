// Smoke test: start server, check /health, /, and voting. Exits non-zero on failure.
const assert = require('assert');
const http = require('http');
const server = require('./server');

function req(method, path) {
  return new Promise((resolve, reject) => {
    const r = http.request({ host: '127.0.0.1', port: server.address().port, method, path }, res => {
      let body = '';
      res.on('data', d => (body += d));
      res.on('end', () => resolve({ status: res.statusCode, body }));
    });
    r.on('error', reject);
    r.end();
  });
}

server.listen(0, async () => {
  try {
    const h = await req('GET', '/health');
    assert.strictEqual(h.status, 200);
    assert.strictEqual(JSON.parse(h.body).status, 'ok');
    assert.strictEqual((await req('POST', '/vote/cats')).status, 303);
    const home = await req('GET', '/');
    assert.ok(home.body.includes('Cats: 1'));
    assert.strictEqual((await req('GET', '/nope')).status, 404);
    console.log('All tests passed');
    server.close();
  } catch (e) {
    console.error('Test failed:', e.message);
    process.exit(1);
  }
});
