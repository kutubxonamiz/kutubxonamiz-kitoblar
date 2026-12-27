// Kutubxonamiz ilovasining eng so'nggi APK faylini beradi.
const APK = 'https://github.com/kutubxonamiz/kutubxonamiz-kitoblar/releases/latest/download/Kutubxonamiz.apk';

export async function onRequest() {
  const up = await fetch(APK, { redirect: 'follow', cf: { cacheEverything: true, cacheTtl: 3600 } });
  if (!up.ok) return new Response('Fayl topilmadi', { status: 502 });
  const h = new Headers();
  const len = up.headers.get('content-length');
  if (len) h.set('content-length', len);
  h.set('content-type', 'application/vnd.android.package-archive');
  h.set('content-disposition', 'attachment; filename="Kutubxonamiz.apk"');
  h.set('cache-control', 'public, max-age=3600');
  return new Response(up.body, { status: 200, headers: h });
}
