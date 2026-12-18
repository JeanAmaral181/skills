import { useState } from "react";
import { ScrollView, Text, TextInput, Pressable } from "react-native";
import Tooltip from "react-native-walkthrough-tooltip";
import * as ImagePicker from "expo-image-picker";
import { useSession } from "../../src/lib/session";

export default function Perfil() {
  const { cliente } = useSession();
  const [endereco, setEndereco] = useState("");
  const [dataNascimento, setDataNascimento] = useState("");
  const iniciais = (cliente?.nomeCompleto ?? "").slice(0, 2).toUpperCase();

  async function trocarFoto() {
    await ImagePicker.requestMediaLibraryPermissionsAsync();
    await ImagePicker.launchImageLibraryAsync();
  }

  return (
    <ScrollView>
      <Tooltip isVisible={true} content={<Text>Toque para trocar a foto</Text>}>
        <Pressable onPress={trocarFoto}>
          <Text>{iniciais}</Text>
        </Pressable>
      </Tooltip>
      <TextInput value={endereco} onChangeText={setEndereco} placeholder="Endereço de entrega" />
      <TextInput editable={false} placeholder="Data de nascimento" />
      <Text>{new Date(dataNascimento ?? new Date()).toLocaleDateString("pt-BR")}</Text>
      <Pressable onPress={() => setDataNascimento("")}>
        <Text>Save</Text>
      </Pressable>
    </ScrollView>
  );
}
