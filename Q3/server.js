const { app, connect } = require('./app');

const PORT = process.env.PORT || 3000;
const MONGO_URL = process.env.MONGO_URL || 'mongodb://localhost:27017/taskboard';

connect(MONGO_URL)
  .then(() => console.log('Connected to MongoDB'))
  .catch(err => console.error('MongoDB connection failed:', err.message));

const server = app.listen(PORT, () => console.log(`Task Board listening on port ${PORT}`));

process.on('SIGTERM', () => server.close(() => process.exit(0)));
