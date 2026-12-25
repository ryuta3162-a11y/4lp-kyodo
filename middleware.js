/**
 * ルートを年末年始LP（/newyear/）に書き換え（URLは / のまま）
 * /xmas/ /12月/ など各ページは直接アクセス可能
 */
export const config = {
  runtime: 'nodejs',
};

export default async function middleware(request) {
  const { rewrite } = await import('@vercel/functions');
  const url = new URL(request.url);
  const dest = new URL('/newyear/', url);
  dest.search = url.search;
  const res = rewrite(dest);
  res.headers.set('Cache-Control', 'no-store, max-age=0, must-revalidate');
  res.headers.set('CDN-Cache-Control', 'no-store');
  res.headers.set('Vercel-CDN-Cache-Control', 'no-store');
  return res;
}
