export default async function handler(req, res) {
    const rawPath = req.query.path;
    const subPath = Array.isArray(rawPath) ? rawPath.join('/') : (rawPath || '');
    const upstreamUrl = `https://api.internal.temp-mail.io/api/v3/${subPath}`;

    const headers = {
        Accept: 'application/json',
        'User-Agent': 'TempMailGenerator/1.0',
    };
    if (req.headers['content-type']) headers['Content-Type'] = req.headers['content-type'];
    if (req.headers.authorization) headers['Authorization'] = req.headers.authorization;

    const init = { method: req.method, headers };
    if (req.method !== 'GET' && req.method !== 'HEAD' && req.body !== undefined) {
        init.body = typeof req.body === 'string' ? req.body : JSON.stringify(req.body);
    }

    try {
        const upstream = await fetch(upstreamUrl, init);
        const text = await upstream.text();
        res.status(upstream.status);
        const ct = upstream.headers.get('content-type');
        if (ct) res.setHeader('Content-Type', ct);
        res.setHeader('Cache-Control', 'no-store');
        return res.send(text);
    } catch (err) {
        return res.status(502).json({ error: `Upstream proxy error: ${err?.message || 'Unknown error'}` });
    }
}
