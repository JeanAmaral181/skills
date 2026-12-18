# Security review: read the code like a pentester

Use when a change touches auth, tokens, permissions, user input, storage, deep
links, WebViews, uploads, secrets, config or anything another account could reach.
The question is not "does it work?" but **"what can account B do to account A's
data, and what can anyone read from the app on the device?"**

This guide is static: what to grep and what to read. To prove a finding against a
running local server (replaying recorded requests with another account's token),
use the `ceo-bug-bash` security front (`references/08-pentest-local.md`), if installed.
IDs: OWASP MASVS v2.1.0, API Security Top 10 2023, Mobile Top 10 2024. Sources were
opened on 2026-12-09 and are listed at the end.

## Workflow

```
1. Surface   list endpoints the app calls and routes/tables/RPCs the server exposes
2. Server    authorization, input, output, limits: the server is the only real gate
3. Client    what ships in the bundle and what stays on the device
4. Rate      severity by what an attacker gains, not by how clever the bug is
5. Fix       at the cause (policy, scope, cast, config), then pin it with a test
```

### 1. Surface

```bash
grep -rnE "fetch\(|axios\.|\.from\(['\"]|\.rpc\(['\"]|\.storage\.from\(|/api/" app src --include=*.ts --include=*.tsx
```
Server side: router file (Phoenix `router.ex`, Express routers), Supabase tables in
exposed schemas and their RLS status. A route the server has and the app no longer
calls is forgotten surface: remove or protect it (API9).

### 2. Server: the checks that matter most

| # | Look for | Safe shape | ID |
|---|---|---|---|
| S1 | Read/update/delete by id without an owner filter | Every query scoped: Supabase policy `using ((select auth.uid()) = user_id)`; Phoenix context filters by `scope.user.id`; Node `WHERE owner_id = req.user.id`. Foreign object → 404, never 200 | API1, MASVS-AUTH-1, M3 |
| S2 | Admin/internal action guarded only by hiding the button | Role checked on the server. Supabase: `revoke execute on function ... from anon, authenticated` for admin RPCs | API5, M3 |
| S3 | Whole request body written to the record | Allowlist of user-editable fields: Ecto `cast/3` with the explicit list; Supabase column grants + `with check`; Node validation schema. `role`, `user_id`, `balance`, `email_verified` never accepted from the client | API3, M4 |
| S4 | Response returns more than the screen shows | Select columns explicitly; serializer allowlist; Supabase views `with (security_invoker = true)`. No `email`, `phone`, hashes or tokens of others | API3, MASVS-PRIVACY-1 |
| S5 | Table in an exposed Supabase schema without RLS; `security definer` functions in exposed schemas | RLS on with `USING` and `WITH CHECK`; definer functions moved out and with `set search_path = ''` | API1 |
| S6 | Login, OTP, reset with no limit, or limit keyed on a forgeable header | Limit per account + IP. Express `trust proxy` = real proxy count, never blind `true`. Phoenix: Hammer or PlugAttack | API4, API2 |
| S7 | JWT verified without a fixed algorithm, or without `exp`/`aud`/`iss` | Algorithm allowlist, claims checked, HS secret ≥ 256 random bits (RFC 8725) | API2, M3 |
| S8 | Token still valid after logout for a sensitive action | Short access-token life. Supabase JWTs stay valid until expiry by design: for sensitive actions check the `session_id` still exists; elsewhere use revocable opaque tokens | API2 |
| S9 | String-built SQL, Ecto `fragment` with interpolation, dynamic SQL in Postgres functions, NoSQL operators from input | Parameterized queries only | API8, M4 |
| S10 | Upload trusting the name, content-type or path | Size and type allowlist by magic bytes, UUID file names, per-user folder (`storage.foldername(name)`), private bucket for user data | API4 |
| S11 | Different message, status or timing for "account exists" | Same generic message and status for existing and missing accounts | API2, MASVS-PRIVACY-2 |
| S12 | Payment, order or invite POST that can run twice | `Idempotency-Key` + unique constraint; Oban `unique` (also `distributed-systems.md`) | API6 |
| S13 | Server fetching a URL the user sent (avatar by URL, webhook, preview) | Scheme/host allowlist; block private and link-local IPs **after** DNS resolution | API7 |
| S14 | Stack traces or SQL in error bodies; CORS `*` with credentials; debug routes on in prod | Generic errors, CORS allowlist, debug only in dev | API8, M8 |

### 3. Client: what ships and what stays on the device

| # | Look for | Safe shape | ID |
|---|---|---|---|
| C1 | Secrets in `EXPO_PUBLIC_*` or `extra` (both are public: plain text in the bundle; `npx expo config --type public` shows `extra`) | Only public-by-design values: API URL, Supabase publishable/anon key, Firebase web config. Never `sb_secret_`, `service_role`, `sk_live_`, private keys. A leaked key is **rotated**, not just removed | M1, MASVS-CRYPTO-2 |
| C2 | Tokens, refresh tokens or PII in AsyncStorage, unencrypted MMKV, or a persisted Redux/Zustand store | `expo-secure-store` (e.g. `WHEN_UNLOCKED_THIS_DEVICE_ONLY` on iOS); persisted caches cleared on logout | M9, MASVS-STORAGE-1 |
| C3 | Logout that only navigates | Revoke on server, wipe SecureStore, `queryClient.clear()`, wipe local DB, unregister push token, reset analytics/Sentry identity | MASVS-STORAGE-2 |
| C4 | WebView with `originWhitelist={['*']}`, `allowFileAccess`, `allowUniversalAccessFromFileURLs`, `mixedContentMode="always"`, unvalidated `onMessage`, token in `injectedJavaScript` | Defaults kept, `onShouldStartLoadWithRequest` domain allowlist, `onMessage` validates origin and shape | MASVS-PLATFORM-2, M4 |
| C5 | Deep-link params (`Linking`, `useURL`, `useLocalSearchParams`) that trigger an action (reset, payment, invite, login) | Deep links only navigate; the action needs a session and a confirmation; no long-lived token in a link | MASVS-PLATFORM-1, M4 |
| C6 | `http://` outside local dev, `NSAllowsArbitraryLoads`, `usesCleartextTraffic` | None in production config; dev vs prod split in `app.config.ts` | MASVS-NETWORK-1, M5 |
| C7 | Tokens, passwords, OTPs or CPF in `console.log` or error reports | Removed; Sentry `beforeSend` scrubs PII | MASVS-STORAGE-2, M6 |
| C8 | Sensitive screens (balance, documents, 2FA) visible in the app switcher | `expo-screen-capture` (`enableAppSwitcherProtectionAsync`, `usePreventScreenCapture`) | MASVS-PLATFORM-3, M6 |
| C9 | Password/OTP fields without `secureTextEntry` and the right `textContentType`/`autoComplete`; secrets copied to the clipboard | Masked fields; no secret left on the clipboard | MASVS-PLATFORM-3 |
| C10 | `android.allowBackup` on while sensitive data lives outside SecureStore | `false` in that case | MASVS-STORAGE-2 |
| C11 | OTA updates without code signing on an app where an update could do harm | `updates.codeSigningCertificate` configured, private key outside the repo (EAS code signing needs a Production/Enterprise plan) | MASVS-CODE-2, M2 |
| C12 | OAuth in an embedded WebView, client secret in the app, no PKCE | External browser + PKCE; secret and code exchange on the server (`architecture-expo.md`) | M1, M3 |

Static tools worth running when present: `gitleaks git . --redact` (history),
`semgrep scan --config p/default --metrics=off`, `mix sobelow` (Phoenix),
`supabase db advisors`. Note: TruffleHog with verification sends the found key to
the provider's API; use `--no-verification` unless the owner agrees.

### 4. Severity

| Level | Examples |
|---|---|
| Critical (blocking) | Read or change another user's data; server secret in the bundle; RLS off on an exposed table |
| High (blocking) | Role escalation; mass assignment of `role`; no rate limit on login/OTP; forged JWT accepted |
| Medium (should-fix) | Account enumeration; extra fields in responses; PII in logs; sensitive screen in the switcher |
| Low (nice-to-have) | Hardening: backup flag, clipboard, pinning |

### 5. Fix and pin

Fix at the cause, never only in the app: the client can be modified. Then pin it:
Supabase `supabase test db` (pgTAP, `set local role authenticated` + `request.jwt.claims`
inside `begin ... rollback`), Firebase `@firebase/rules-unit-testing` `assertFails`,
Phoenix ExUnit with two users, Node supertest with two tokens. A security fix
without a test that tries account B on account A's data is not done.

## Rules

- Never print, paste or persist a real token, key or personal data in the review;
  redact (`eyJ...<redacted>`).
- A "probably fine" on authorization is a suspicion, not a pass: read the query or
  the policy that runs, not the screen that hides the button.
- Findings go to the owner first; no public issue or PR comment with exploit
  details unless the user asks.

## Sources (consulted 2026-12)

- MASVS: https://mas.owasp.org/MASVS/ · MASTG: https://mas.owasp.org/MASTG/
- API Security Top 10 2023: https://api-security.owasp.org/editions/2023/en/0x11-t10
- Mobile Top 10 2024: https://owasp.org/www-project-mobile-top-10/
- Expo env vars: https://docs.expo.dev/guides/environment-variables/ · app config: https://docs.expo.dev/workflow/configuration/
- SecureStore: https://docs.expo.dev/versions/latest/sdk/securestore/ · screen capture: https://docs.expo.dev/versions/latest/sdk/screen-capture/ · EAS code signing: https://docs.expo.dev/eas-update/code-signing/
- React Native security: https://reactnative.dev/docs/security · WebView reference: https://github.com/react-native-webview/react-native-webview/blob/master/docs/Reference.md
- Supabase RLS: https://supabase.com/docs/guides/database/postgres/row-level-security · sessions: https://supabase.com/docs/guides/auth/sessions · Storage access: https://supabase.com/docs/guides/storage/security/access-control · advisors: https://supabase.com/docs/guides/database/database-advisors
- Phoenix scopes: https://phoenix.hexdocs.pm/scopes.html · Sobelow: https://github.com/nccgroup/sobelow
- OWASP cheat sheets (Mass Assignment, Authentication, File Upload, Injection Prevention, Forgot Password): https://cheatsheetseries.owasp.org/
- JWT best practices, RFC 8725: https://www.rfc-editor.org/rfc/rfc8725 · OAuth security BCP, RFC 9700: https://www.rfc-editor.org/rfc/rfc9700
- gitleaks: https://github.com/gitleaks/gitleaks · TruffleHog: https://github.com/trufflesecurity/trufflehog · Semgrep CLI: https://docs.semgrep.dev/cli-reference
