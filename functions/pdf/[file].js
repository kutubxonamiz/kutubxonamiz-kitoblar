// Kitob PDF'ini GitHub relizidan olib, sayt nomidan beradi (o'qish va yuklab olish uchun).
const SRC = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/download/kitoblar/';

export async function onRequest({ params, request }) {
  const m = String(params.file || '').match(/^([0-9a-f]{16})\.pdf$/);
  if (!m) return new Response('Topilmadi', { status: 404 });
  const url = new URL(request.url);
  const fwd = new Headers();
  const range = request.headers.get('Range');
  if (range) fwd.set('Range', range);
  const up = await fetch(SRC + m[1] + '.pdf', { headers: fwd, redirect: 'follow', cf: { cacheEverything: true, cacheTtl: 86400 } });
  if (!up.ok && up.status !== 206) return new Response('Topilmadi', { status: up.status === 404 ? 404 : 502 });
  const h = new Headers();
  for (const k of ['content-length', 'content-range', 'etag', 'last-modified']) {
    const v = up.headers.get(k);
    if (v) h.set(k, v);
  }
  const name = (url.searchParams.get('n') || (m[1] + '.pdf')).replace(/[^A-Za-z0-9._-]/g, '-');
  h.set('content-type', 'application/pdf');
  h.set('accept-ranges', 'bytes');
  h.set('content-disposition', (url.searchParams.get('dl') ? 'attachment' : 'inline') + '; filename="' + name + '"');
  h.set('cache-control', 'public, max-age=86400');
  return new Response(up.body, { status: up.status, headers: h });
}
