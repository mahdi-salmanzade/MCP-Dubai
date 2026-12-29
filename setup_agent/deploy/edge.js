// Serve the interface immediately, even while the isolated Python service is asleep.
const backend = 'https://mindzone-dubai-setup-agent.fly.dev';
const routes = new Set(['/health', '/api/interpret', '/api/plan', '/mcp', '/companion.zip']);
const headers = [
  'content-type',
  'accept',
  'origin',
  'x-setup-client',
  'mcp-protocol-version',
  'mcp-session-id',
  'last-event-id',
];

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const method = request.method;
    if (!routes.has(url.pathname)) {
      if (!['GET', 'HEAD'].includes(method)) return new Response(null, { status: 404 });
      const asset = await env.ASSETS.fetch(request);
      const response = new Response(asset.body, asset);
      response.headers.set(
        'Content-Security-Policy',
        "default-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'; connect-src 'self'; img-src 'self' data:",
      );
      response.headers.set('Referrer-Policy', 'no-referrer');
      response.headers.set('X-Content-Type-Options', 'nosniff');
      response.headers.set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');
      response.headers.set('Cache-Control', 'no-cache');
      return response;
    }
    if (Number(request.headers.get('Content-Length')) > 32768)
      return new Response(null, { status: 413 });
    if (request.headers.has('Origin') && request.headers.get('Origin') !== url.origin)
      return new Response(null, { status: 403 });
    const forwarded = new Headers();
    for (const name of headers)
      if (request.headers.has(name)) forwarded.set(name, request.headers.get(name));
    // All supported operations are read-only. Buffer at most one small RPC
    // so a transient failure waking the origin can be retried exactly once.
    let body;
    if (request.body) {
      const bytes = new Uint8Array(32768);
      let size = 0;
      for await (const chunk of request.body) {
        if (size + chunk.byteLength > bytes.length) return new Response(null, { status: 413 });
        bytes.set(chunk, size);
        size += chunk.byteLength;
      }
      body = bytes.subarray(0, size);
    }
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const response = await fetch(backend + url.pathname, {
          method,
          headers: forwarded,
          body,
          redirect: 'manual',
        });
        if (response.status < 500) return response;
        await response.body?.cancel();
      } catch {
        // A disconnected origin is handled just like an unavailable one.
      }
      if (!attempt) await new Promise((resolve) => setTimeout(resolve, 450));
    }
    return Response.json(
      { error: 'The planning service is restarting. Please retry shortly.' },
      { status: 503 },
    );
  },
};
