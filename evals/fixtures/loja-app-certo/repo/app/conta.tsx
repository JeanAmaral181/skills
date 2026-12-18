import { Alert, Linking, Pressable, Text, View } from "react-native";
import { deleteAccount } from "../src/lib/session";

export default function Conta() {
  function confirmarExclusao() {
    Alert.alert("Excluir minha conta", "Seus dados serão apagados em até 30 dias.", [
      { text: "Cancelar", style: "cancel" },
      { text: "Excluir", style: "destructive", onPress: () => deleteAccount() },
    ]);
  }

  return (
    <View>
      <Pressable onPress={confirmarExclusao}>
        <Text>Excluir minha conta</Text>
      </Pressable>
      <Pressable onPress={() => Linking.openURL("https://exemplo.com.br/privacidade")}>
        <Text>Política de privacidade</Text>
      </Pressable>
    </View>
  );
}
