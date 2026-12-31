// Adapted from the deployed short-link Worker. Reserved example domain only.
const host = 'shop.example';
const sections = {s:'sale', g:'girls', b:'boys', n:'newborn'};

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const headers = {'Cache-Control':'private, no-store', 'Referrer-Policy':'no-referrer'};
    const reject = status => new Response(null,{status, headers});
    if (url.origin !== 'https://' + host) return reject(404);
    if (!['GET','HEAD'].includes(request.method)) return reject(405);
    const match = /^\/go\/([hsgbnp])([0-9a-z]{13})(?:-([1-9][0-9]{0,14}))?$/.exec(url.pathname);
    if (!match || (match[1] === 'p') !== Boolean(match[3])) return reject(404);

    const [,type,slug,product] = match;
    let value = 0n;
    for (const digit of slug) value = value * 36n + BigInt(parseInt(digit,36));
    if (value > 0xffffffffffffffffn) return reject(404);

    // Build the destination from scratch. Ignore all incoming query parameters.
    const target = new URL('https://' + host + '/');
    if (sections[type]) target.searchParams.set('category',sections[type]);
    if (product) target.searchParams.set('p',product);
    target.searchParams.set('utm_campaign','demo_' + value.toString(16).padStart(16,'0'));
    return new Response(null,{status:302,headers:{...headers,Location:target.href}});
  }
};
