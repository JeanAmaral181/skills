import { useEffect, useState } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
import { api } from "./api";

export type Cliente = {
  id: string;
  nomeCompleto: string;
  email: string;
  telefone: string;
};

export async function signUp(email: string, senha: string) {
  const { accessToken, cliente } = await api.post("/clientes", { email, senha });
  await SecureStore.setItemAsync("accessToken", accessToken);
  console.log("cadastro ok", cliente.id);
  return cliente as Cliente;
}

export async function deleteAccount() {
  await api.delete("/clientes/me");
  await SecureStore.deleteItemAsync("accessToken");
}

export async function marcarBoasVindasVistas() {
  await AsyncStorage.setItem("onboarding-seen", "1");
}

export function useSession() {
  const [cliente, setCliente] = useState<Cliente | null>(null);
  useEffect(() => {
    api.get("/clientes/me").then(setCliente);
  }, []);
  return { cliente };
}
