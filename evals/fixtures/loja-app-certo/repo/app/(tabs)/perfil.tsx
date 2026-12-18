import { useEffect, useState } from "react";
import { KeyboardAvoidingView, Linking, ScrollView, Text, TextInput, Pressable } from "react-native";
import AsyncStorage from "@react-native-async-storage/async-storage";
import * as ImagePicker from "expo-image-picker";
import { router } from "expo-router";
import { useSession } from "../../src/lib/session";
import { iniciais } from "../../src/lib/formato";

export default function Perfil() {
  const { cliente } = useSession();
  const [endereco, setEndereco] = useState("");
  const [dataNascimento, setDataNascimento] = useState("");
  const [mostrarDica, setMostrarDica] = useState(false);

  useEffect(() => {
    AsyncStorage.getItem("tip-foto-seen").then((visto) => setMostrarDica(!visto));
  }, []);

  async function trocarFoto() {
    await AsyncStorage.setItem("tip-foto-seen", "1");
    setMostrarDica(false);
    const atual = await ImagePicker.getMediaLibraryPermissionsAsync();
    if (!atual.granted && !atual.canAskAgain) {
      await Linking.openSettings();
      return;
    }
    const pedido = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (pedido.granted) await ImagePicker.launchImageLibraryAsync();
  }

  return (
    <KeyboardAvoidingView behavior="padding" style={{ flex: 1 }}>
      <ScrollView>
        {mostrarDica && <Text>Toque nas iniciais para trocar a foto</Text>}
        <Pressable onPress={trocarFoto}>
          <Text>{iniciais(cliente?.nomeCompleto ?? "?")}</Text>
        </Pressable>
        <TextInput value={endereco} onChangeText={setEndereco} placeholder="Endereço de entrega" />
        <TextInput value={dataNascimento} onChangeText={setDataNascimento} placeholder="Data de nascimento (dd/mm/aaaa)" />
        <Pressable onPress={() => router.push("/conta")}>
          <Text>Salvar</Text>
        </Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
