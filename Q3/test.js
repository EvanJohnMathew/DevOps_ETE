// Tests that run without a database: the app must start and report health.
const assert = require('assert');
const { app } = require('./app');

const server = app.listen(0, async () => {
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    const health = await fetch(`${base}/health`);
    assert.strictEqual(health.status, 200);
    assert.strictEqual((await health.json()).status, 'ok');

    const home = await fetch(`${base}/`);
    assert.strictEqual(home.status, 200);
    assert.ok((await home.text()).includes('Task Board'));

    const empty = await fetch(`${base}/tasks`, { method: 'POST', redirect: 'manual',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: 'title=' });
    assert.strictEqual(empty.status, 400);

    const badDelete = await fetch(`${base}/tasks/not-an-id/delete`, { method: 'POST', redirect: 'manual' });
    assert.strictEqual(badDelete.status, 400);

    console.log('All tests passed');
  } catch (e) {
    console.error('Test failed:', e.message);
    process.exitCode = 1;
  } finally {
    server.close();
  }
});
