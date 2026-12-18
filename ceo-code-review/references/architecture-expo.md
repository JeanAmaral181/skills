# Architecture for Expo / React Native apps with a server

Use in Design mode: choosing or questioning folders, state, offline, backend, auth,
API style, push, OTA. Every option below lists when to pick it and what it costs.
Sources were opened on 2026-12-09 ("consulted 2026-12"). **[unverified]** = not
confirmed in an opened source. **[application]** = our reading, not the source's words.

## How to run a design decision

1. **Recall and map first** (SKILL steps 1-2). The repo's existing pattern wins
   unless it is the cause of the problem.
2. **State the constraints in numbers**: users, records per account, screens,
   offline need, multi-tenant, team size, budget, deadline.
3. **Design it twice**: at least 2 options from the tables below, with pros, cons,
   cost and lock-in (`software-design.md`).
4. **Check the field-app rule**: an installed app does not update with the server.
   Every contract (REST, tRPC, push payload, local schema, runtimeVersion) must work
   with old builds or be versioned (`distributed-systems.md`).
5. **Write the ADR** (template at the end) with an exit plan and a concrete
   "revisit when" trigger.

## 0. Versions (December 2026)

| Fact | Source |
|---|---|
| Expo SDK 58 is current (Oct 15, 2026): RN 0.88, React 19.3, Node ≥ 22.13. SDK 57 = RN 0.86. The new Expo Go runs only SDK 58. | https://docs.expo.dev/versions/latest/ , https://expo.dev/changelog/sdk-58 |
| RN 0.82 was the first New-Architecture-only release; RN 0.89 (Dec 9, 2026) keeps removing the legacy one. | https://reactnative.dev/blog |
| SDK 58: Expo Router data loaders, SSR, middleware and native tabs are stable; `expo-sqlite` dropped libSQL; `expo-notifications` shows foreground notifications by default; RTL on by default. | https://expo.dev/changelog/sdk-58 |

Consequence: every native library must run on the New Architecture. Test in a
development build, not Expo Go. Always confirm the installed version before
quoting an API (`npx expo --version`, `node_modules/<pkg>/package.json`).

## 1. Project structure

| Option | Pick when | Cost | Source |
|---|---|---|---|
| `src/app` holds routes only, code elsewhere | Default for any new expo-router app | Any non-route file in `app/` becomes a route | https://docs.expo.dev/router/basics/core-concepts/ |
| Thin route + `src/features/<x>/` (screen, components, `api.ts`, store) | Several domains, more than one dev | More folders and an import rule to enforce. Route is one line: `export { PostDetailScreen as default } from '@/features/feed/post-detail-screen'` | https://github.com/obytes/react-native-template-obytes |
| Thin route + `screens/` | Same screen served by several routes | Little | https://expo.dev/blog/expo-app-folder-structure-best-practices |
| React Navigation in code + `src/screens`, `src/state` | Large, older app with heavily custom navigation | No file routing, no typed routes for free. Bluesky (SDK 58) and Ignite do this | https://github.com/bluesky-social/social-app , https://github.com/infinitered/ignite |
| `+api` routes in `app/api/` + `server/` | A light backend in the same project (OAuth code exchange, webhooks) | Server code needs its own lint rules and must never reach the bundle | https://expo.dev/blog/expo-app-folder-structure-best-practices |

Domain logic lives outside routes and visual components: in `features/<x>/` and in
one API client module (`lib/api`). A validation rule the server also applies goes
into a shared schema package, not duplicated in the screen **[application]**.

Red flags: components or tests inside `app/`; a screen importing `axios`,
`supabase` or `firebase`; cross-feature imports; a `utils/` folder with hundreds of
files and no owner (Expensify `src/libs`: 514 entries, 176 `*Utils.ts`, counted via
the GitHub API in 2026-12, a shallow-module smell that only works with strong discipline).

### Monorepo with the server

| Option | Pick when | Cost | Source |
|---|---|---|---|
| Workspaces: `apps/mobile`, `apps/server`, `packages/shared` | TS server, sharing types and zod schemas | Metro is auto-configured since SDK 52. Isolated installs since SDK 54 but "some packages still fail" (pnpm: `nodeLinker: hoisted`). Two RN versions in one monorepo are not supported | https://docs.expo.dev/guides/monorepos/ |
| tRPC monorepo (create-t3-turbo) | 100% TS with Next.js web + Expo | The app takes the `api` package **as a devDependency only**: types in, no server code in the bundle | https://github.com/t3-oss/create-t3-turbo |
| Separate repos + generated contract (OpenAPI → TS client) | Server in Elixir, Rails, Go, or separate teams | No shared zod; the contract becomes a versioned artifact **[application]** | — |

Red flags: two `react-native` entries in the lockfile; a shared package importing
Node-only code; `packages/shared` becoming "utils for everything".

## 2. Server state vs client state

Server data is a **cache**, not app state. "Server cache has inherently different
problems from UI state" (https://kentcdodds.com/blog/application-state-management-with-react).
"React Query is an async state manager"; do not copy server data into a global store
(https://tkdodo.eu/blog/react-query-as-a-state-manager).

| Server state | Pick when | Cost | Source |
|---|---|---|---|
| TanStack Query v5 | Default for REST, tRPC or a BaaS SDK | The only one in the comparison with offline mutations. On RN wire `onlineManager` (NetInfo/expo-network) and `focusManager` (AppState). Persisted offline mutations need `setMutationDefaults` + `resumePausedMutations`, and `gcTime` ≥ `maxAge` | https://tanstack.com/query/latest/docs/framework/react/react-native , …/plugins/persistQueryClient , …/comparison |
| SWR | Small app, team already uses SWR | No offline mutations; RN needs `initFocus`/`initReconnect` and a cache provider | https://swr.vercel.app/docs/advanced/react-native |
| RTK Query | App already on Redux Toolkit | No offline mutations | https://redux.js.org/introduction/why-rtk-is-redux-today |
| Apollo / urql | Backend is already GraphQL | Apollo has the normalized cache; `@defer` and multipart subscriptions need streaming polyfills on RN. urql offline **[unverified]** | https://www.apollographql.com/docs/react/integrations/react-native |
| tRPC + TanStack Query | TS server in the same monorepo | New projects use `@trpc/tanstack-react-query`; the classic `@trpc/react-query` only gets bug fixes | https://trpc.io/docs/client/react |

One query-key factory per feature, keys next to the queries, export only custom
hooks (https://tkdodo.eu/blog/effective-react-query-keys). Bluesky keeps one file per
resource in `src/state/queries`.

| Client state | Pick when | Cost | Source |
|---|---|---|---|
| Local state + lifting | Always first | "Keep state as local as possible" | kentcdodds.com (above) |
| Context | Global value that rarely changes (theme, session, locale) | Re-renders every consumer; use several small providers | same |
| Zustand | Global UI/app state (session, preferences, drafts) | Small; `persist` details **[unverified]** (doc page 404) | https://zustand.docs.pmnd.rs/ |
| Jotai | Much derived, fine-grained state | Atomic model, re-renders only on used atoms | https://jotai.org/ |
| Legend-State v3 | State + persistence + sync in one place | Still labelled beta; no documented conflict strategy | https://legendapp.com/open-source/state/v3/sync/persist-sync/ |
| Redux Toolkit | Large app, many devs, time-travel devtools | Most ceremony | redux.js.org (above) |

Avoid: API responses copied into Zustand/Redux (stale copy without revalidation);
one giant Context; two server-cache systems in one app; form state in a global store.

## 3. Offline-first and local data

Expo's own guide: local-first brings speed, offline use and collaboration, but
server-only actions need visible "queued/sending/accepted/failed" states and "the
tools are early" (https://docs.expo.dev/guides/local-first/).

Worth it **[application]** when offline use is a business requirement (field work,
logistics, health, travel), long edits must not be lost, or real-time collaboration
suffers from latency. Not worth it for an online "list + detail + form" app,
sensitive multi-tenant data (cross-account leaks on the device), or a team with no
one to run a sync server. The cheap middle ground: persisted TanStack Query + paused
mutations.

| Option | Pick when | Cost | Source |
|---|---|---|---|
| react-native-mmkv v4 | Small sync key-value (prefs, flags, persisted cache) | Nitro module, RN ≥ 0.76. Plain text unless encryption is on. Speed claims **[unverified]** | https://github.com/mrousavy/react-native-mmkv |
| `expo-sqlite/kv-store` | Key-value with no extra native lib | Drop-in for AsyncStorage, sync methods | https://docs.expo.dev/versions/latest/sdk/sqlite/ |
| expo-sqlite (+ Drizzle) | Relational local data, big cache, drafts | Migrations via `PRAGMA user_version` or Drizzle `useMigrations`; SQLCipher not in Expo Go; you write the sync | same + https://orm.drizzle.team/docs/connect-expo-sqlite |
| op-sqlite | Max performance, SQLCipher, base of PowerSync | Dev build only | https://github.com/OP-Engineering/op-sqlite |
| WatermelonDB | Tens of thousands of records, own backend | You implement the server side of sync. New Arch not stated **[unverified]**; Mattermost runs it on Expo 55 | https://github.com/Nozbe/WatermelonDB |
| PowerSync | Postgres/MongoDB/MySQL source, serious offline | Reads via Sync Streams; **writes go to your backend**. Price/self-host **[unverified]** | https://docs.powersync.com/intro/powersync-overview |
| ElectricSQL | Read-path sync from Postgres only | Writes through your API | https://electric.ax/docs/intro |
| Zero (Rocicorp) | Postgres with logical replication, "instant" UI | 1.x stable in 2026; Postgres 15+ `wal_level=logical`; RN needs a `kvStore` | https://zero.rocicorp.dev/docs/react-native |
| Replicache | Never for new projects | Maintenance mode, migrate to Zero | https://replicache.dev/ |
| Firestore offline | Already on Firebase | On by default on mobile, 100 MB cache | https://firebase.google.com/docs/firestore/manage-data/enable-offline |

Red flags: local SQLite with no schema migration plan; local DB not wiped on logout
(account B sees account A); a sync engine chosen without knowing how conflicts
resolve; tokens or PII in unencrypted MMKV.

## 4. Backend and API style

| Option | Pick when | Cost and lock-in | Source |
|---|---|---|---|
| Supabase | Postgres + auth + storage, small team | Free tier pauses after 1 week idle; Pro US$25/mo. Lock-in low-medium: it is Postgres, but RLS, auth and edge functions are the platform's **[application]**. Session storage: `LargeSecureStore` (AES key in SecureStore, data encrypted in AsyncStorage) | https://supabase.com/pricing , https://supabase.com/docs/reference/javascript/initializing |
| Firebase | Realtime/offline ready, Google push and analytics | JS SDK runs in Expo Go but lacks Analytics/Crashlytics; RN Firebase needs a dev build. Billed per document read, which punishes lists that re-read **[application]**. Lock-in high | https://docs.expo.dev/guides/using-firebase/ , https://firebase.google.com/pricing |
| Convex | Reactive TS app without cache/invalidation work | Self-host under FSL (Apache-2.0 after 2 years). No offline story in the realtime doc. Price **[unverified]** | https://docs.convex.dev/realtime , https://docs.convex.dev/self-hosting |
| Appwrite | Open-source BaaS with an Expo quickstart | Push needs a dev build. License/self-host **[unverified]** | https://appwrite.io/docs/quick-starts/react-native |
| Own server (Node, Phoenix, Rails) | Rich business rules, multi-tenant, integrations, predictable cost | You build auth, push and realtime. Phoenix Channels: one multiplexed socket, rejoin with backoff, `authToken` as a function, `reconnectWhenHidden`. Lock-in minimal | https://phoenix.hexdocs.pm/js/ |

| API style | When | Trade-off |
|---|---|---|
| REST + TanStack Query | Default, any server | Manual invalidation; contract via OpenAPI |
| GraphQL | Many screens needing different shapes of the same graph | Normalized cache vs schema/server cost |
| tRPC | TS server in the same monorepo | End-to-end types, but old builds in the field still call old procedures: a rename breaks them **[application]** |
| WebSocket / Channels | Chat, presence, collaboration | Reconnect, rejoin and state after background must be handled |

Red flags: the BaaS SDK (`supabase.from`, `firestore.collection`) called from dozens
of screens; authorization only in the client; Firebase for heavily relational data.

## 5. Authentication

| Topic | Rule | Source |
|---|---|---|
| OAuth in a native app | External browser + PKCE; embedded webviews are forbidden (RFC 8252 §5, §8.12, §6) | https://www.rfc-editor.org/rfc/rfc8252.html |
| expo-auth-session | `usePKCE` defaults to true; "Never put any secret keys inside your application code" | https://docs.expo.dev/versions/latest/sdk/auth-session/ |
| Code exchange | On the server or an API route, which issues the session | https://docs.expo.dev/develop/authentication/ |
| Native sign-in | Google on Android, Sign in with Apple on iOS (Apple may reject Google-only login) | same + https://docs.expo.dev/guides/google-authentication/ |
| Token storage | `expo-secure-store`. ~2048-byte practical limit on older iOS; iOS data may survive uninstall, Android's does not; `AFTER_FIRST_UNLOCK` if read in background; biometric change invalidates a `requireAuthentication` key | https://docs.expo.dev/versions/latest/sdk/securestore/ |
| Refresh | Public clients: refresh token rotation or sender-constrained (RFC 9700 §2.2.2). In the app: one refresh in flight, queue the 401s, log out if refresh fails **[application]** | https://www.rfc-editor.org/rfc/rfc9700.html |
| Protected routes | `Stack.Protected guard={...}`; "not a replacement for server-side authentication" | https://docs.expo.dev/router/advanced/protected/ |
| Logout **[application]** | Revoke on server, wipe SecureStore, `queryClient.clear()`, wipe the account's MMKV/SQLite, unregister the push token, reset analytics/Sentry identify | — |

Red flags: token in AsyncStorage or unencrypted MMKV; client secret in the bundle;
webview OAuth; N parallel refreshes; logout that only navigates to the login screen.

## 6. Cross-cutting choices

| Topic | Options → when | Cost / red flags | Source |
|---|---|---|---|
| Push | Expo Push Service by default; FCM/APNs direct for fine control | Expo: 600/s per project, at-least-once (may duplicate), read receipts. No push in Expo Go since SDK 53 | https://docs.expo.dev/push-notifications/faq/ |
| OTA | Pick `runtimeVersion` policy **before the first update**: `fingerprint` (safest), `appVersion` (forget-to-bump risk), `nativeVersion`, manual | Wrong runtime loads JS that calls a missing native module. Roll out by percentage; upload Sentry source maps for every update | https://docs.expo.dev/eas-update/runtime-versions/ , https://docs.expo.dev/eas-update/rollouts/ |
| Flags | PostHog (flags + analytics + replay) | A flag is not API versioning | https://posthog.com/docs/libraries/react-native |
| Errors | `@sentry/react-native` (Bluesky, Expensify, Mattermost) | OTA without source maps = unreadable stacks; tag the update id | https://docs.expo.dev/guides/using-sentry/ |
| i18n | `expo-localization` + i18next or Lingui; `Intl` for dates and numbers | Translate app name and permission strings via `locales` | https://docs.expo.dev/guides/localization/ |
| Forms | react-hook-form + `zodResolver` (`Controller` on RN), or TanStack Form | Schema can come from the shared package | https://react-hook-form.com/docs/useform |
| Styling | StyleSheet; NativeWind; Uniwind; Unistyles 3 (New Arch, no Expo Go); Tamagui | Tamagui's compiler flattens only part of real apps' components. Theming detail: `ceo-ux` | https://www.unistyl.es/v3/start/getting-started , https://tamagui.dev/docs/intro/introduction |
| Lists | FlashList v2 (New Arch only, no `estimatedItemSize`); Legend List for chat | Benchmarks **[unverified]** | https://shopify.github.io/flash-list/docs/v2-changes , https://github.com/LegendApp/legend-list |

## 7. What real apps chose (package.json read via GitHub, 2026-12)

| App | Stack | Takeaway |
|---|---|---|
| Bluesky social-app | Expo 58, React Navigation, TanStack Query 5, MMKV, Sentry, Lingui | `src/state/queries` one file per resource; `src/storage` is a typed, account-scoped wrapper |
| Expensify App | Expo 58, Onyx (own local store), FlashList + Legend List | A huge `src/libs` is a navigation cost |
| Mattermost mobile | Expo 55, expo-router, WatermelonDB, FlashList | `app/client/{rest,websocket}` separate from `app/database`: local DB is the UI's source |
| obytes template | Expo 54, expo-router, TanStack Query, Zustand, MMKV, Uniwind | Thin route → `features/<x>`; `lib/api` is the only HTTP client |
| Ignite | Expo 55, React Navigation 7, apisauce, MMKV | `apiProblem.ts` maps every failure to a union (`timeout`, `cannot-connect`, `unauthorized`, ...): screens handle a kind, not an HTTP status |

## 8. Deep modules in an Expo app (all [application])

| Where | Deep module | Leak to avoid |
|---|---|---|
| API client | One `lib/api`: auth header, single-flight refresh, retry, error mapping, base URL per env. Screens call `usePosts()` | Screens importing `supabase`/`axios`; changing backend means editing 80 files |
| Feature hooks | `features/x/api.ts` exports hooks only; keys and fetchers private | Query keys built by hand in many screens; invalidation silently breaks |
| Local storage | Typed, account-scoped wrapper over MMKV/SQLite | `storage.getString('user_123_token')` everywhere; logout misses keys |
| Session | `signIn`, `signOut`, `getAccessToken` hide SecureStore, refresh and cleanup | Each screen deciding what logout clears |
| Push | One `notifications` module: token, permission, deep-link routing | Token logic duplicated in onboarding and settings |
| Errors | API client returns a typed result (ok / known error); idempotency key on retried mutations | Each screen with its own `try/catch` for the same 401 |
| Shallow layers | Do not stack `repository → service → useCase → hook` that only forward | Pass-through methods, the book's classic red flag |

## 9. Rules of thumb

1. Server data lives in TanStack Query, never copied into a global store.
2. No offline-first without a business requirement; start with persisted cache + paused mutations.
3. One module knows the backend; that keeps lock-in reversible.
4. `app/` holds routes only.
5. Tokens only in SecureStore; logout clears everything.
6. OAuth only with external browser + PKCE; secrets only on the server.
7. Choose the `runtimeVersion` policy before the first OTA.
8. Every native lib must support the New Architecture; test in a dev build.
9. Monorepo only when code is truly shared; the API package is a devDependency.
10. The app in the field does not update with the server: contracts stay compatible or get versioned.

## ADR template

```markdown
# ADR-NNN: <decision in one sentence>
Date: YYYY-MM-DD · Status: proposed | accepted | superseded by ADR-MMM

## Context
Problem, constraints (offline? multi-tenant? team? budget? deadline?), numbers.

## Options (at least 2: design it twice)
1. <A>: pros / cons / cost / lock-in
2. <B>: pros / cons / cost / lock-in

## Decision
<option> because <the criterion that decided>.

## Consequences
- What gets easier / harder
- Public contract affected (API, local schema, push payload, runtimeVersion)
- How to leave this decision (exit plan and cost)

## Revisit when
<concrete trigger: >50k MAU, first customer asks for offline, cost > US$X/month>
```

Save ADRs in the app repo (`docs/adr/`), unless the repo is read-only (then deliver the ADR in the chat), and `cortex remember` the decision with `--kind decision`.
