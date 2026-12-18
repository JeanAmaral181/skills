defmodule Loja.MixProject do
  use Mix.Project

  def project do
    [app: :loja, version: "0.1.0", elixir: "~> 1.18", deps: deps()]
  end

  def application, do: [mod: {Loja.Application, []}, extra_applications: [:logger]]

  defp deps do
    [
      {:phoenix, "~> 1.8.1"},
      {:ecto_sql, "~> 3.13"},
      {:postgrex, ">= 0.0.0"},
      {:swoosh, "~> 1.19"},
      {:stripity_stripe, "~> 3.2"},
      {:req, "~> 0.5"},
      {:jason, "~> 1.4"},
      {:pdf_util, github: "exemplo-org/pdf_util", branch: "main"}
    ]
  end
end
