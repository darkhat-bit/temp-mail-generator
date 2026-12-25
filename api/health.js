export default function handler(req, res) {
    res.status(200).json({
        ok: true,
        proxies: ['/api/mailtm', '/api/tempmail'],
    });
}
