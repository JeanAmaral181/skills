const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

export function formatarPreco(valor: number) {
  return moeda.format(valor);
}

export function plural(n: number, um: string, varios: string) {
  return `${n} ${n === 1 ? um : varios}`;
}

export function resumoDoPedido(p: { id: string; itens: number; criadoEm: string }) {
  return [`Pedido ${p.id}`, plural(p.itens, "item", "itens"), p.criadoEm].join(" | ");
}

export function iniciais(nome: string) {
  const partes = nome.trim().split(/\s+/);
  return (partes[0][0] + (partes.length > 1 ? partes[partes.length - 1][0] : "")).toUpperCase();
}
