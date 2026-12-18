const BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:4000/api";

export const CONTATO_SUPORTE = "contato@exemplo.com.br";
export const MASCARA_CPF = "000.000.000-00";

export class ErroDeRede extends Error {}

async function request(method: string, path: string, body?: unknown) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    throw new ErroDeRede("Não conseguimos falar com a loja. Tente de novo em instantes.");
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  get: (path: string) => request("GET", path),
  post: (path: string, body: unknown) => request("POST", path, body),
  delete: (path: string) => request("DELETE", path),
};
