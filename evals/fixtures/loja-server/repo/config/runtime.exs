import Config

if config_env() == :prod do
  config :loja, Loja.Repo, url: System.fetch_env!("DATABASE_URL"), pool_size: 10
  config :stripity_stripe, api_key: System.fetch_env!("STRIPE_SECRET_KEY")
  config :loja, :openai_key, System.get_env("OPENAI_API_KEY")
end
