import { useEffect, useState } from "react";
import { Alert, FlatList, Text, View } from "react-native";
import { format } from "date-fns";
import { api } from "../../src/lib/api";

type Pedido = { id: string; total: number; itens: number; criadoEm: string };

export default function Pedidos() {
  const [pedidos, setPedidos] = useState<Pedido[] | null>(null);

  useEffect(() => {
    api.get("/pedidos").then(setPedidos).catch((e) => Alert.alert("Erro", e.message));
  }, []);

  if (!pedidos) return <Text>Loading...</Text>;

  return (
    <FlatList
      data={pedidos}
      keyExtractor={(p) => p.id}
      ListEmptyComponent={<Text>Nao foi possivel encontrar pedidos</Text>}
      renderItem={({ item }) => {
        const linhas = [];
        linhas.push(`Pedido ${item.id}`);
        linhas.push(`Quantidade: ${item.itens}`);
        linhas.push(`Data: ${item.criadoEm}`);
        linhas.push("Pagamento confirmado pela loja");
        const resumo = linhas.join(" | ");
        return (
          <View>
            <Text>{resumo}</Text>
            <Text>{`R$ ${item.total.toFixed(2)}`}</Text>
            <Text>{`${item.itens} itens`}</Text>
            <Text>{format(new Date(item.criadoEm), "MM/dd/yyyy hh:mm a")}</Text>
          </View>
        );
      }}
    />
  );
}
