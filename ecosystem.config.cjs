/** PM2 process file for production (API only — frontend is static behind nginx). */
module.exports = {
  apps: [
    {
      name: 'lastik-api',
      cwd: './backend',
      script: 'dist/index.js',
      instances: 1,
      exec_mode: 'fork',
      env: {
        NODE_ENV: 'production',
        HOST: '127.0.0.1',
        PORT: 3001,
      },
      max_memory_restart: '450M',
      time: true,
      out_file: './logs/api-out.log',
      error_file: './logs/api-error.log',
      merge_logs: true,
    },
  ],
};
