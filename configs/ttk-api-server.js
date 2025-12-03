const http = require('http');
const url = require('url');

const PORT = 5050;

// API pour l'UI Testing Toolkit
const apiServer = http.createServer((req, res) => {
  const parsedUrl = url.parse(req.url, true);
  const path = parsedUrl.pathname;
  
  console.log(`${new Date().toISOString()} - ${req.method} ${path}`);
  
  // CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }
  
  // GET /api/config/user
  if (req.method === 'GET' && path === '/api/config/user') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      VERSION: "1.0",
      CALLBACK_ENDPOINT: "http://localhost:4040",
      CALLBACK_RESOURCE_ENDPOINTS: {
        enabled: false
      }
    }));
    return;
  }
  
  // GET /api/config/system
  if (req.method === 'GET' && path === '/api/config/system') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      HOSTING_ENABLED: false,
      CONFIG_VERSIONS: {
        userConfig: "1.0",
        systemConfig: "1.0"
      }
    }));
    return;
  }
  
  // GET /api/health
  if (req.method === 'GET' && path === '/api/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ status: 'OK' }));
    return;
  }
  
  // GET /api/testcases
  if (req.method === 'GET' && path.startsWith('/api/testcases')) {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify([]));
    return;
  }
  
  // GET /api/history
  if (req.method === 'GET' && path.startsWith('/api/history')) {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify([]));
    return;
  }
  
  // GET /api/reports
  if (req.method === 'GET' && path.startsWith('/api/reports')) {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify([]));
    return;
  }
  
  // Default response
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ message: 'OK' }));
});

apiServer.listen(PORT, '0.0.0.0', () => {
  console.log(`TTK API Server running on port ${PORT}`);
});
