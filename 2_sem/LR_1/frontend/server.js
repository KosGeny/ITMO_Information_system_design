import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = process.env.PORT || 3000;

// Статика из build директории
app.use(express.static(path.join(__dirname, 'build')));

// API proxy (опционально, для разработки)
const API_URL = process.env.API_URL || 'http://localhost:8000';

if (process.env.NODE_ENV === 'development') {
  import('http-proxy-middleware').then(({ createProxyMiddleware }) => {
    app.use('/api', createProxyMiddleware({
      target: API_URL,
      changeOrigin: true,
    }));
  });
}

// SPA fallback
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'build', 'index.html'));
});

app.listen(PORT, () => {
  console.log(`Frontend server running on port ${PORT}`);
});
