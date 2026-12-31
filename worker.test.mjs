import test from 'node:test';
import assert from 'node:assert/strict';
import worker from './worker.mjs';
const run = (path,method='GET') => worker.fetch(new Request('https://shop.example/go/'+path,{method}));

test('all six routes preserve campaign precision',async () => {
  for (const kind of 'hsgbnp') {
    for (const id of [0n,1n,1234567890n,2n**64n-1n]) {
      const key = kind + id.toString(36).padStart(13,'0') + (kind==='p'?'-415':'');
      const response = await run(key+'?next=https://elsewhere.example');
      assert.equal(response.status,302);
      const dest = new URL(response.headers.get('location'));
      assert.equal(dest.origin,'https://shop.example');
      assert.equal(dest.searchParams.has('next'),false);
      assert.equal(dest.searchParams.get('p'),kind==='p'?'415':null);
      assert.equal(dest.searchParams.get('utm_campaign'),'demo_'+id.toString(16).padStart(16,'0'));
      assert.equal(dest.searchParams.get('category'),({s:'sale',g:'girls',b:'boys',n:'newborn'})[kind]??null);
    }
  }
});
test('reject malformed routes',async () => {
  for (const path of ['hzzzzzzzzzzzzz','p0000000000000','h0000000000000-1','bad'])
    assert.equal((await run(path)).status,404);
});
test('only GET and HEAD', async () => {
  assert.equal((await run('h0000000000000','HEAD')).status,302);
  assert.equal((await run('h0000000000000','POST')).status,405);
});
