import { Text, View, Pressable } from "react-native";
import { router } from "expo-router";
import { marcarBoasVindasVistas } from "../src/lib/session";

export default function BoasVindas() {
  async function comecar() {
    await marcarBoasVindasVistas();
    router.replace("/(tabs)/pedidos");
  }

  return (
    <View style={{ flex: 1, padding: 24 }}>
      <Text>Bem-vindo à Loja</Text>
      <Text>Faça seu primeiro pedido em menos de um minuto.</Text>
      <Pressable onPress={comecar}>
        <Text>Ver ofertas</Text>
      </Pressable>
    </View>
  );
}
