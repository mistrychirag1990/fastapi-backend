const path = require('path');

module.exports = {
  apps: [
    {
      name: 'Shree-Bhagwati-BE',
      script: process.env.PYTHON_INTERPRETER || (process.platform === 'win32' ? 'python.exe' : 'python'),
      interpreter: 'none',
      args: '-m uvicorn V1.loader.server:app --host 0.0.0.0 --port 7001 --workers 4 --env-file .env',
      cwd: __dirname,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env_file: '.env',
      env: {
        NODE_ENV: 'production'
      },
      error_file: path.join(__dirname, 'logs', 'err.log'),
      out_file: path.join(__dirname, 'logs', 'out.log'),
      log_file: path.join(__dirname, 'logs', 'combined.log'),
      time: true
    }
  ]
};
