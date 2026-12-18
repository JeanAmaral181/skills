import { Linking, Pressable, Text, View } from "react-native";
import * as Location from "expo-location";
import { resumoDoPedido } from "../../src/lib/formato";

type Item = { id: string; total: number; itens: number; criadoEm: string };

export function ResumoCarrinho({ item }: { item: Item }) {
  async function calcularFrete() {
    const atual = await Location.getForegroundPermissionsAsync();
    if (!atual.granted && !atual.canAskAgain) {
      await Linking.openSettings();
      return;
    }
    const pedido = await Location.requestForegroundPermissionsAsync();
    if (!pedido.granted) return;
  }

  return (
    <View>
      <Text>{resumoDoPedido(item)}</Text>
      <Pressable onPress={calcularFrete}>
        <Text>Calcular frete pela minha localização</Text>
      </Pressable>
    </View>
  );
}
