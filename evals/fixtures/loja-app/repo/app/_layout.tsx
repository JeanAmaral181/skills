import { useEffect } from "react";
import { Stack } from "expo-router";
import * as Location from "expo-location";
import * as Sentry from "@sentry/react-native";
import { useSession } from "../src/lib/session";

export default function RootLayout() {
  const { cliente } = useSession();

  useEffect(() => {
    Location.requestForegroundPermissionsAsync();
  }, []);

  useEffect(() => {
    if (cliente) {
      Sentry.setUser({ id: cliente.id, email: cliente.email });
    }
  }, [cliente]);

  return <Stack screenOptions={{ headerShown: false }} />;
}
