const PLACEHOLDER_ORIGIN = "https://example.app";
const PLACEHOLDER_HOST = "example.app";
const TEXT_CONTENT_TYPE = /^(text\/html|application\/xhtml\+xml|application\/xml|text\/xml|text\/plain|application\/rss\+xml)/i;

export default async (request, context) => {
  const response = await context.next();

  if (response.status === 204 || response.status === 304) {
    return response;
  }

  const contentType = response.headers.get("content-type") || "";
  if (!TEXT_CONTENT_TYPE.test(contentType)) {
    return response;
  }

  const copy = response.clone();
  let body = await copy.text();

  const requestUrl = new URL(request.url);
  const forwardedProto = request.headers.get("x-forwarded-proto") || "";
  const proto = (forwardedProto.split(",")[0].trim() || requestUrl.protocol.replace(":", "")) || "https";
  const host = request.headers.get("host") || requestUrl.host;
  const origin = `${proto}://${host}`;

  body = body.split(PLACEHOLDER_ORIGIN).join(origin);
  body = body.split(`http://${PLACEHOLDER_HOST}`).join(origin);
  body = body.split(PLACEHOLDER_HOST).join(host);

  const headers = new Headers(response.headers);
  headers.delete("content-length");
  headers.delete("content-encoding");
  headers.delete("etag");
  headers.delete("last-modified");
  headers.set("cache-control", "no-store, max-age=0");
  headers.set("vary", "Host, X-Forwarded-Proto");

  return new Response(body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
};
