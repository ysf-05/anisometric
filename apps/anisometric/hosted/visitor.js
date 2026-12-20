export async function pseudonym(address, secret) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const buf = await crypto.subtle.sign(
    "HMAC",
    key,
    enc.encode(Math.floor(Date.now() / 86400000) + "/" + address),
  );
  return Array.from(new Uint16Array(buf, 0, 8), (n) => n.toString(16)).join(
    ":",
  );
}
