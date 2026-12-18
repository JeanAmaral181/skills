import { useState } from "react";
import { Text, View, Pressable } from "react-native";
import PagerView from "react-native-pager-view";
import { router } from "expo-router";

const SLIDES = [
  { titulo: "Bem-vindo à Loja", texto: "Tudo o que você precisa num lugar só." },
  { titulo: "Ofertas do dia", texto: "Descontos novos toda manhã." },
  { titulo: "Entrega rápida", texto: "Acompanhe o pedido até a sua porta." },
];

export default function Onboarding() {
  const [hasSeenOnboarding, setHasSeenOnboarding] = useState(false);

  function concluir() {
    setHasSeenOnboarding(true);
    router.replace("/(tabs)/pedidos");
  }

  if (hasSeenOnboarding) return null;

  return (
    <PagerView style={{ flex: 1 }} initialPage={0}>
      {SLIDES.map((slide) => (
        <View key={slide.titulo} style={{ flex: 1, padding: 24 }}>
          <Text>{slide.titulo}</Text>
          <Text>{slide.texto}</Text>
          <Pressable onPress={concluir}>
            <Text>Começar</Text>
          </Pressable>
        </View>
      ))}
    </PagerView>
  );
}
