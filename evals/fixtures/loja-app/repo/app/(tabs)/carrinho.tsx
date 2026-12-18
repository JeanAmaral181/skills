import { Text, View } from "react-native";

type Item = { id: string; total: number; itens: number; criadoEm: string };

export function ResumoCarrinho({ item }: { item: Item }) {
        const linhas = [];
        linhas.push(`Pedido ${item.id}`);
        linhas.push(`Quantidade: ${item.itens}`);
        linhas.push(`Data: ${item.criadoEm}`);
        linhas.push("Pagamento confirmado pela loja");
        const resumo = linhas.join(" | ");
  return (
    <View>
      <Text>{resumo}</Text>
    </View>
  );
}
