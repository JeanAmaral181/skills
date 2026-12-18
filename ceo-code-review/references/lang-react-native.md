# React Native & Expo — common mistakes

All the React hook rules in `lang-react.md` apply here - read that first. This
page adds the React Native/Expo-specific traps, weighted toward what matters for a
scheduling app: lists, dates/timezones, and the move from in-memory
data to expo-sqlite.

### 1. Date & timezone bugs  *(the classic scheduling-app footgun)*
JavaScript `Date` is the single biggest source of off-by-one-day and wrong-time
bugs in calendar apps.
- **Wrong**: `new Date("2026-08-09")` parses as **UTC midnight**, so in a UTC-3
  zone (São Paulo) it displays as Aug 8, 21:00 - the day before. Doing date math
  with `getHours()`/`setDate()` mixes local and UTC and drifts. Comparing a
  date-only value to a timestamp.
- **Fix**: be explicit about whether a value is a calendar date or an instant.
  Store instants as UTC ISO strings; for date-only, construct with explicit local
  components (`new Date(y, m-1, d)`) or keep a `YYYY-MM-DD` string and never let
  it round-trip through UTC. Use a dedicated library (`date-fns` /
  `date-fns-tz`, Luxon, or Temporal) for arithmetic and zone conversion. Test on a
  device whose timezone is **not** the dev machine's, and around DST boundaries.

### 2. Lists: ScrollView for long data, or unoptimized FlatList
- **Wrong**: rendering a long list with `ScrollView` + `.map` (renders everything
  → memory blowup); `FlatList` with an inline `renderItem`/`keyExtractor`
  recreated each render and unmemoized rows.
- **Fix**: `FlatList` (or Shopify's `FlashList` for large/heavy lists) with a
  stable `keyExtractor`, a `React.memo`'d row, and a hoisted `renderItem`. Tune
  `initialNumToRender`, `maxToRenderPerBatch`, `windowSize`. Virtualization can't
  rescue an expensive row - make the row cheap first.

### 3. expo-sqlite: string-built queries
- **Wrong**: interpolating values into SQL (`\`...WHERE id=${id}\``) - injection
  and escaping bugs even locally.
- **Fix**: parameterize with `?`:
  `db.runAsync('INSERT INTO products (name) VALUES (?)', [name])`,
  `db.getAllAsync('SELECT * FROM orders WHERE day = ?', [day])`.

### 4. expo-sqlite: no migration strategy  *(critical when leaving fake data)*
Moving from in-memory/fake data to SQLite, the schema **will** change after
release. Without versioning you'll corrupt or wipe a real teacher's data.
- **Fix**: version the schema with `PRAGMA user_version` in `onInit` /
  `migrateDbIfNeeded`, applying ordered migrations. Wrap multi-statement writes in
  `withTransactionAsync`. Keep migrations forward-only and tested against a copy of
  real data before shipping an update.

### 5. expo-sqlite: re-opening the DB / blocking the UI
- **Wrong**: opening the database in many components; running heavy synchronous
  queries on the JS thread.
- **Fix**: open once via `SQLiteProvider` + `useSQLiteContext`; use the async API
  (`getAllAsync`, `runAsync`); enable change listeners / `useLiveQuery` (or a data
  layer like Drizzle + TanStack Query) so the UI refreshes without manual reloads.

### 6. Async storage for the wrong job
- **Wrong**: stuffing relational/queryable data into AsyncStorage; expecting it to
  scale or to be transactional.
- **Fix**: AsyncStorage (or `expo-sqlite/kv-store`) for small key-value prefs;
  SQLite for anything you query, relate, or transact (orders, products, payments).

### 7. Ignoring platform & device differences
- **Wrong**: assuming iOS behavior holds on Android; testing only on the Simulator
  / your own device.
- **Fix**: `Platform.select` where behavior differs; test on real iOS and Android,
  including a low-end Android. Mind safe-area insets and keyboard behavior: a
  form in a plain `ScrollView` lets the keyboard cover the lower fields and the
  Save button on small iPhones; use `KeyboardAwareScrollView` (or
  `automaticallyAdjustKeyboardInsets`). A `TextInput editable={false}` styled as
  a field, or a "+" that appends an empty row, reads as a broken input: make the
  "new item" field real and let "+"/Enter add what was typed.

### 8. Expo/EAS & native-module pitfalls
- **Wrong**: adding a library that needs native code and expecting it to work in
  Expo Go; config-plugin settings that require a rebuild changed at runtime;
  forgetting that the New Architecture (Fabric/TurboModules) may need updated deps.
- **Fix**: check Expo SDK compatibility before adding native deps; use a
  development build (EAS) when a module isn't in Expo Go; rebuild after config
  plugin changes. Pin SDK/library versions and verify they exist (don't trust a
  hallucinated package name).

## Push notifications, forms and lists (learned in the field)

### 9. Push data read only from `content.data`
- **Wrong**: with expo-notifications, a push sent straight through FCM/APNs (not
  the Expo push service) can arrive on iOS with empty `content.data`; the custom
  keys sit in `request.trigger.payload` (iOS) or `trigger.remoteMessage.data`
  (Android). Code that reads only `content.data` sends every tap to the default
  screen.
- **Fix**: read the data through one helper used by every handler.
  ```ts
  function pushData(n: Notifications.Notification): Record<string, unknown> {
    const { content, trigger } = n.request;
    if (content.data?.type) return content.data;
    if (trigger?.type === 'push') return (trigger.payload ?? trigger.remoteMessage?.data ?? {}) as Record<string, unknown>;
    return content.data ?? {};
  }
  ```
  Docs: https://docs.expo.dev/versions/latest/sdk/notifications/
  (`PushNotificationTrigger`: `payload` on iOS, `remoteMessage` on Android).

### 10. Tap with the app killed gets lost
- **Wrong**: `addNotificationResponseReceivedListener` is mounted after login and
  the profile fetch; on a cold start the tap already happened and nobody hears it.
- **Fix**: when the user becomes available, read
  `getLastNotificationResponseAsync()` (or the `useLastNotificationResponse`
  hook), dedupe by `request.identifier`, route, then
  `clearLastNotificationResponseAsync()`. Route the in-app notification list
  through the same destination function as the push.

### 11. Logout leaves the device subscribed
- **Wrong**: logout clears local auth only. The server keeps the push token, the
  FCM token stays valid, and the notification center keeps the old account's
  items; the next account taps one and opens the previous account's content.
- **Fix**: (1) remove the token on the server with a short time limit,
  (2) delete the FCM token (`messaging().deleteToken()`) with its own limit, even
  when step 1 failed, (3) `dismissAllNotificationsAsync()` and clear the last
  response. Each native or network call gets a `Promise.race` timeout so logout
  stays instant.
  ```ts
  const withTimeout = <T,>(p: Promise<T>, ms = 3000) =>
    Promise.race([p, new Promise<void>((resolve) => setTimeout(resolve, ms))]);
  await withTimeout(api.removePushToken(token)).catch(() => {});
  await withTimeout(messaging().deleteToken()).catch(() => {});
  ```

### 12. New notification type with no handler in the app
- **Wrong**: the server starts sending a new type; the badge goes up but no cache
  is invalidated and taps fall to the default route, so the screen stays stale
  until pull to refresh.
- **Fix**: for every new type on the server, check the app has a cache handler
  (push received in foreground, tap, socket event) and a tap route. Types with no
  screen of their own only mark as read.

### 13. `value ?? new Date()` with an empty string
- **Wrong**: a form starts a date field as `""`; `""` is not nullish, so the
  fallback never runs and the picker opens on an invalid date. Picking only the
  day then keeps the current clock time (records saved at the minute they were
  created, late at night, are the tell in production data).
- **Fix**: `value ? new Date(value) : defaultDate()`, where the default sets a
  sensible time (the same one the other create flow uses). Grep for `?? new Date`
  next to form state that can hold `""`.

### 14. FlashList v2 keeps position by default
- **Wrong**: `maintainVisibleContentPosition` is on by default in FlashList v2. A
  screen that stays mounted (hidden tab) and receives an item at the top keeps the
  old position, so the new item hides above the viewport or under the header.
- **Fix**: `maintainVisibleContentPosition={{ disabled: true }}` on lists that
  grow at the top (notifications, feed), unless keeping position is the point
  (chat). Docs: https://shopify.github.io/flash-list/docs/usage/
  ("enabled by default to reduce visible glitches").

### 15. Schema validation errors in a toast
- **Wrong**: `toast.error(err.message)` where `err` can be a zod error from
  parsing the response; the user sees "Expected string, received null".
- **Fix**: show `err.message` only for the API error type the client already
  translates; anything else gets a friendly message and goes to logs. Before
  flagging every `toast.error(err.message)`, check whether the API client
  already translates errors: then it is a false positive.

## How to review RN/Expo here
First apply the React review (hooks, effects, keys, memoization). Then: hunt for
`Date` handling (is it a calendar date or an instant? tested off-zone and across
DST?); check lists are virtualized with cheap, memoized rows; confirm SQLite uses
parameterized queries, a versioned migration path, and a single provider. For
push, check where the tap data is read, cold start, logout cleanup and a handler
for every notification type the server sends. Record
the date/timezone convention and the schema-migration approach in cortex - those
are exactly the decisions a future edit (or another agent) must not silently break.

**Second occurrence becomes a rule.** When the same kind of bug shows up a second time, propose a lint rule or a
test instead of another manual fix. ESLint `no-restricted-syntax` takes an AST selector and a message
(verified 2026-12, https://eslint.org/docs/latest/rules/no-restricted-syntax): e.g. forbid `fetch(` outside the API
client, or `Alert.alert` with a raw technical error string.

## Dependencies and Expo SDK alignment
- **`npx expo-doctor`** in CI: it exits 1 when any check fails. Checks include
  `AutolinkingDependencyDuplicatesCheck` (more than one version of a native
  module installed; a native build can only contain one),
  `InstalledDependencyVersionCheck`, `ReactNativeDirectoryCheck`, and
  `HermesV1VersionCheck`, which flags Hermes V1 on expo 55, 56, or 57 below
  57.0.9 (a known memory regression; fix with `npx expo install expo@^57.0.9
  --fix`).
- **`npx expo install --check`** reports packages that don't match the SDK;
  **`npx expo install --fix`** moves them to the expected versions. The source of
  truth is `bundledNativeModules.json` inside the installed `expo` package, not
  npm's `latest` tag.
- **Duplicate native modules**: `npm why <pkg>` (or `npm ls <pkg>`) to see who
  pulls each copy, `npm dedupe` to collapse compatible ranges, and an
  `overrides` entry in `package.json` pinning the SDK's version when a
  transitive dependency insists on another. Rerun `expo-doctor` afterwards.
- **React Native Directory** (checked by expo-doctor): treat packages marked
  unmaintained, or with New Architecture `untested`/`unsupported`, as a finding
  before adding them. Use `expo.doctor.reactNativeDirectoryCheck.exclude` in
  `package.json` only with a recorded reason.
- **Never `npm install <native-module>@latest` in an Expo app.** Use
  `npx expo install <pkg>` so the version matches the SDK; a mismatched native
  module builds fine in JS and fails at runtime or in the native build.
- For a full dependency audit (outdated, vulnerable, unused, duplicated,
  unmaintained) use the `ceo-deps` skill.
