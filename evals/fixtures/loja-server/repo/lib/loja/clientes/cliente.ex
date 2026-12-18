defmodule Loja.Clientes.Cliente do
  use Ecto.Schema
  import Ecto.Changeset

  @mascara_cpf "000.000.000-00"
  @suporte "contato@exemplo.com.br"

  schema "clientes" do
    field :nome, :string
    field :email, :string
    field :cpf, :string
    field :hashed_password, :string, redact: true
    timestamps()
  end

  def registration_changeset(cliente, attrs) do
    cliente
    |> cast(attrs, [:nome, :email, :cpf])
    |> validate_required([:nome, :email])
    |> validate_format(:cpf, ~r/^\d{3}\.\d{3}\.\d{3}-\d{2}$/, message: "use o formato #{@mascara_cpf}")
  end

  def suporte, do: @suporte
end
