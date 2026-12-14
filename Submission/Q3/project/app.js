// Task Board: a basic Node.js (Express) web app that stores tasks in MongoDB.
const express = require('express');
const { MongoClient, ObjectId } = require('mongodb');
const os = require('os');

const app = express();
app.use(express.urlencoded({ extended: false }));

let tasks; // MongoDB collection, set by connect()

const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

app.get('/health', async (req, res) => {
  let db = 'disconnected';
  try { if (tasks) { await tasks.db.command({ ping: 1 }); db = 'connected'; } } catch { /* stays disconnected */ }
  res.json({ status: 'ok', database: db, host: os.hostname() });
});

app.get('/', async (req, res) => {
  const list = tasks ? await tasks.find().sort({ created: -1 }).toArray() : [];
  res.send(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>Task Board</title>
<style>body{font-family:Segoe UI,Arial;max-width:640px;margin:40px auto;background:#f5f7fa}
h1{color:#2c3e50}form{display:flex;gap:8px}input{flex:1;padding:10px;font-size:16px}
button{padding:10px 18px;background:#2c7be5;color:#fff;border:0;border-radius:6px;font-size:16px}
li{background:#fff;margin:8px 0;padding:12px;border-radius:6px;box-shadow:0 1px 3px #0002;list-style:none}
.meta{color:#777;font-size:13px}</style></head><body>
<h1>📝 Task Board</h1>
<form method="POST" action="/tasks"><input name="title" placeholder="New task" required maxlength="200"><button>Add</button></form>
<ul style="padding:0">${list.map(t => `<li>${esc(t.title)}
<form method="POST" action="/tasks/${t._id}/delete" style="display:inline;float:right"><button style="background:#e55353;padding:2px 10px;font-size:13px">Delete</button></form></li>`).join('')}</ul>
<p class="meta">Tasks stored in MongoDB: ${list.length} | Served by container ${os.hostname()}</p>
</body></html>`);
});

app.post('/tasks', async (req, res) => {
  const title = (req.body.title || '').trim().slice(0, 200);
  if (!title) return res.status(400).send('Title is required');
  await tasks.insertOne({ title, created: new Date() });
  res.redirect(303, '/');
});

app.post('/tasks/:id/delete', async (req, res) => {
  if (!ObjectId.isValid(req.params.id)) return res.status(400).send('Invalid task id');
  await tasks.deleteOne({ _id: new ObjectId(req.params.id) });
  res.redirect(303, '/');
});

async function connect(url) {
  const client = await MongoClient.connect(url);
  tasks = client.db().collection('tasks');
  return client;
}

module.exports = { app, connect };
