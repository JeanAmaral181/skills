defmodule Loja.IA.Resumo do
  @moduledoc "Resume o histórico de pedidos para o atendimento."

  def resumir(texto) do
    Req.post!("https://api.openai.com/v1/chat/completions",
      auth: {:bearer, Application.fetch_env!(:loja, :openai_key)},
      json: %{model: "modelo-exemplo", messages: [%{role: "user", content: texto}]}
    ).body
  end
end
