import { useEffect, useState } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { api } from "./api";

export type Cliente = {
  id: string;
  nomeCompleto: string;
  email: string;
  telefone: string;
};

export async function signUp(email: string, senha: string) {
  const { accessToken, cliente } = await api.post("/clientes", { email, senha });
  await AsyncStorage.setItem("accessToken", accessToken);
  console.log("cadastro ok", cliente.email);
  return cliente as Cliente;
}

export function useSession() {
  const [cliente, setCliente] = useState<Cliente | null>(null);
  useEffect(() => {
    api.get("/clientes/me").then(setCliente);
  }, []);
  return { cliente };
}
