/**
 * serve command - Start web server to preview reports
 */

import { Command } from 'commander';
import * as http from 'http';
import * as fs from 'fs-extra';
import * as path from 'path';

export async function serveCommand(options: {
  port: string;
  dir: string;
}): Promise<void> {
  const { port, dir } = options;
  const portNum = parseInt(port, 10);

  if (!fs.existsSync(dir)) {
    console.error(`错误: 报告目录不存在: ${dir}`);
    process.exit(1);
  }

  const mimeTypes: Record<string, string> = {
    '.html': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.json': 'application/json',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.ico': 'image/x-icon'
  };

  const server = http.createServer((req, res) => {
    let filePath = path.join(dir, req.url === '/' ? 'index.html' : req.url!);

    const ext = path.extname(filePath);
    const contentType = mimeTypes[ext] || 'application/octet-stream';

    fs.readFile(filePath)
      .then(content => {
        res.writeHead(200, { 'Content-Type': contentType });
        res.end(content);
      })
      .catch(() => {
        res.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' });
        res.end('<html><body><h1>404 - 文件未找到</h1></body></html>');
      });
  });

  server.listen(portNum, () => {
    console.log(`报告预览服务器已启动: http://localhost:${portNum}`);
    console.log(`报告目录: ${dir}`);
    console.log('按 Ctrl+C 停止服务器');
  });
}
