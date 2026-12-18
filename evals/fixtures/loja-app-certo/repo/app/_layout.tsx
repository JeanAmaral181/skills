import { useEffect } from "react";
import { Stack } from "expo-router";
import * as Sentry from "@sentry/react-native";
import { useSession } from "../src/lib/session";

export default function RootLayout() {
  const { cliente } = useSession();

  useEffect(() => {
    if (cliente) {
      Sentry.setUser({ id: cliente.id });
    }
  }, [cliente]);

  return <Stack screenOptions={{ headerShown: false }} />;
}
