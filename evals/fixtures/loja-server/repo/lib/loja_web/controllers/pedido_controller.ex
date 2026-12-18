defmodule LojaWeb.PedidoController do
  use LojaWeb, :controller
  require Logger

  def create(conn, params) do
    Logger.info("novo pedido #{inspect(params)}")

    with {:ok, quantidade} <- Map.fetch(params, "quantidade"),
         true <- is_integer(quantidade) and quantidade > 0,
         true <- quantidade <= 99,
         {:ok, produto_id} <- Map.fetch(params, "produto_id"),
         true <- is_binary(produto_id) and byte_size(produto_id) > 0,
         {:ok, pedido} <- Loja.Pedidos.criar(conn.assigns.cliente, params) do
      Logger.info("pedido #{pedido.id} criado")
      json(conn, %{id: pedido.id})
    else
      _ -> conn |> put_status(422) |> json(%{erro: "pedido inválido"})
    end
  end
end
