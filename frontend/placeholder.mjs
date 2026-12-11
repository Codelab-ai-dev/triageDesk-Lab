// Placeholder dev server until TD-003 scaffolds SvelteKit. It reads
// public/index.html on every request, so edits made on the host through the
// bind mount show up without a restart and without relying on file events.
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';

const page = new URL('./public/index.html', import.meta.url);

createServer(async (_req, res) => {
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
  res.end(await readFile(page));
}).listen(5173, '0.0.0.0', () => {
  console.log('Frontend placeholder listening on :5173');
});
