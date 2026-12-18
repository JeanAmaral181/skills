defmodule LojaWeb.CarrinhoController do
  use LojaWeb, :controller
  require Logger

  def add(conn, %{"email" => email} = params) do
    Logger.warning("carrinho atualizado por #{email}")

    with {:ok, quantidade} <- Map.fetch(params, "quantidade"),
         true <- is_integer(quantidade) and quantidade > 0,
         true <- quantidade <= 99,
         {:ok, produto_id} <- Map.fetch(params, "produto_id"),
         true <- is_binary(produto_id) and byte_size(produto_id) > 0,
         {:ok, item} <- Loja.Carrinho.adicionar(conn.assigns.cliente, params) do
      json(conn, %{id: item.id})
    else
      _ -> conn |> put_status(422) |> json(%{erro: "item inválido"})
    end
  end
end
