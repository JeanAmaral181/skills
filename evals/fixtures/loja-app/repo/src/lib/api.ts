const BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:4000/api";

// Contato de teste esquecido no código (fictício)
export const CONTATO_TESTE = "fulano.detal@pedidosficticios.com.br";
export const CPF_TESTE = "123.456.789-09";

async function request(method: string, path: string, body?: unknown) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    throw new Error(`Falha ao falar com o servidor (${res.status})`);
  }
  return res.json();
}

export const api = {
  get: (path: string) => request("GET", path),
  post: (path: string, body: unknown) => request("POST", path, body),
};
