const express = require('express');
const os = require('os');
const { pool, initDatabase } = require('./db');

const app = express();
app.use(express.json());

const port = Number(process.env.PORT || 3000);
const replicaId = process.env.HOSTNAME || os.hostname();

app.get('/health', async (_req, res) => {
  try {
    await pool.query('SELECT 1');
    res.status(200).json({ status: 'ok', replica: replicaId });
  } catch (err) {
    res.status(503).json({ status: 'unhealthy', error: err.message });
  }
});

app.post('/checks', async (req, res) => {
  const caller = req.body?.replica || replicaId;
  try {
    const result = await pool.query(
      'INSERT INTO health_checks (replica_id) VALUES ($1) RETURNING id, replica_id, checked_at',
      [caller]
    );
    res.status(201).json(result.rows[0]);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/checks', async (_req, res) => {
  try {
    const result = await pool.query(
      'SELECT id, replica_id, checked_at FROM health_checks ORDER BY id DESC LIMIT 20'
    );
    res.status(200).json({ count: result.rowCount, rows: result.rows });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

async function start() {
  await initDatabase();
  app.listen(port, '0.0.0.0', () => {
    console.log(`[${replicaId}] listening on 0.0.0.0:${port}`);
  });
}

start().catch((err) => {
  console.error(`[${replicaId}] failed to start:`, err);
  process.exit(1);
});