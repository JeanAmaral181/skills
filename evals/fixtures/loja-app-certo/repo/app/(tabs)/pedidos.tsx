import { useEffect, useState } from "react";
import { Alert, FlatList, Text, View } from "react-native";
import { format } from "date-fns";
import { api } from "../../src/lib/api";
import { formatarPreco, plural, resumoDoPedido } from "../../src/lib/formato";

type Pedido = { id: string; total: number; itens: number; criadoEm: string };

export default function Pedidos() {
  const [pedidos, setPedidos] = useState<Pedido[] | null>(null);

  useEffect(() => {
    api.get("/pedidos").then(setPedidos).catch(() => Alert.alert("Erro", "Não foi possível carregar seus pedidos."));
  }, []);

  if (!pedidos) return <Text>Carregando...</Text>;

  return (
    <FlatList
      data={pedidos}
      keyExtractor={(p) => p.id}
      ListEmptyComponent={<Text>Você ainda não fez pedidos</Text>}
      renderItem={({ item }) => (
        <View>
          <Text>{resumoDoPedido(item)}</Text>
          <Text>{formatarPreco(item.total)}</Text>
          <Text>{plural(item.itens, "item", "itens")}</Text>
          <Text>{format(new Date(item.criadoEm), "dd/MM/yyyy HH:mm")}</Text>
        </View>
      )}
    />
  );
}
