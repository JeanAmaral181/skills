# Senior Review Checklist

The lens a senior engineer applies: not "does it run?" but "would I want to own
this in two years, and does it solve the *right* problem?". Work top-to-bottom -
intent first, polish last - because a beautifully formatted function that solves
the wrong problem is still wrong.

## Table of contents
1. [Review order](#review-order)
2. [Severity language](#severity-language)
3. [The eight pillars](#the-eight-pillars)
4. [The parameter & scalability lens](#the-parameter--scalability-lens)
5. [Critical paths deserve extra scrutiny](#critical-paths)
6. [Quick pass vs deep pass](#quick-pass-vs-deep-pass)

## Review order
Mirror how strong reviewers actually read a change:
1. **Intent** - what problem is this solving? Does the change match a real
   requirement, or is it solving an imagined one? If intent is unclear, stop and
   ask; everything downstream depends on it.
2. **Skim** - is the scope reasonable? Does the structure conceptually make sense?
3. **Deep dive** - correctness, scalability, coupling, edge cases. Look at what
   *matters*, not only at what changed (a one-line change can break invariants
   established elsewhere - which is why you read the surrounding code, not just
   the diff).
4. **Polish** - naming, readability, duplication, tests, docs.

## Severity language
Classify every finding so the author knows what blocks the merge. Vague reviews
that bury a security hole next to a nit are how real defects slip through.
- **Blocking (must-fix)** - security flaws, functional defects, data loss,
  requirement violations, anything that causes an incident.
- **Should-fix** - performance problems, missing error handling, duplication,
  weak abstractions, missing tests on risky paths.
- **Nice-to-have** - style and naming preferences outside an agreed standard.
  Mark these clearly as optional; phrase as questions, not commands.

Before reporting, read the called function: a suspected crash or missing case is
often handled one level down. Label each finding "confirmed by reading" or
"suspicion".

## The eight pillars
Distilled from Google/Microsoft/AWS/OWASP review practice. Use it as a sweep,
not a recitation - skip what doesn't apply. Pillars 2, 3, 4, 5 and 8 live in
`ai-failure-modes.md` (one copy; they apply to any code, not only AI's).

### 1. Logic & correctness  *(the most expensive class of defect)*
- Does it do what it claims for the normal case?
- **Edge cases**: empty input, null/None, zero, negative, very large, unicode,
  duplicate keys, concurrent callers, partial failure.
- Off-by-one, boundary conditions, integer/float overflow, timezone/locale.
- Are invariants preserved? Did the change weaken a guarantee elsewhere relies on?
- State changes decided from a value read earlier (start of the request, a
  struct passed in) race with a concurrent writer: re-read under a lock and
  decide again on the fresh value.
- Did a range replacement delete code it was not asked to touch? Compare the
  list of functions/exports before and after, and run the main flow in the
  browser or app before shipping (see ai-failure-modes #10).

### 2. Error handling & resilience
Owner: `ai-failure-modes.md` #3 (guards, timeouts, retries at one level, no
network call inside a transaction, errors defined out of existence).

### 3. Security
Owner: `ai-failure-modes.md` #9 (injection, IDOR, secrets, session ending,
trust boundaries); deep pass in `security-review.md`.

### 4. Performance & resource use
Owner: `ai-failure-modes.md` #6 (N+1, unbounded work, hot-path complexity,
repeated I/O, resource leaks).

### 5. Duplication (DRY)
Owner: `ai-failure-modes.md` #1 (run `dup_scan`, near-identical blocks, a second
helper or dependency for a job one already does, `ceo-deps` on dependency
changes).

### 6. Maintainability & design
- **Single responsibility** - does each unit do one thing?
- **Deep modules** - simple interface over meaningful implementation; avoid
  shallow wrappers that just forward calls.
- **Information hiding** - does one design decision (a format, a protocol, a
  business rule) live in more than one module? Is the code split by execution
  order (read / process / write) when those steps share knowledge?
- Naming matches the codebase's existing vocabulary (see pillar 8).
- Reasonable nesting depth; complex logic is commented with *why*, not *what*.
  A long method that is cohesive is fine: split only if the pieces get simpler
  interfaces, not to hit a line count.
- Full red-flag sweep with diagnostic questions: `software-design.md`.
- SOLID / GRASP applied where natural - not cargo-culted.

### 7. Tests
- Do tests exist for the new behavior and for the risky edge cases?
- Do they test behavior through public interfaces, not implementation details?
- Would they actually fail if the behavior broke? (A test that always passes is
  worse than no test - it gives false confidence.)
- For a race, prefer a deterministic test (stale input, row changed underneath)
  over threads and sleeps.
- Right layer: pure logic in unit tests, screens with React Native Testing Library
  and a mocked network (MSW), only vital flows in E2E (Maestro). No full-screen
  snapshots, no `sleep`; async UI waits with `findBy`/`waitFor`.
- A bug fix comes with a test at the lowest layer that reproduces it, and that
  test fails when the fix is reverted. In an Expo app with `ceo-mobile-qa`
  installed, the setup and the traps (MSW 3 in Jest, `expo/fetch` stub) are in its
  `references/15-suite-de-testes-automatizados.md`.

### 8. Consistency with local conventions
Owner: `ai-failure-modes.md` #2 (naming, layout, error and log style, existing
abstractions, conventions recalled from and written back to cortex).

## The parameter & scalability lens
For non-trivial functions, interrogate the signature - this is where "acts like a
senior" shows up most:
- **Every parameter must earn its place.** For each one ask: what does it do, why
  is it here, who passes it? A parameter that's always the same value, never read,
  or only threaded through to a deeper call is a smell.
- **Boolean/flag parameters** that switch behavior often signal two functions
  wearing one coat - consider splitting.
- **Would this signature survive 10x scale or a second caller?** Hardcoded limits,
  positional args that will grow, a function that secretly depends on global
  state, an interface that leaks implementation - all are scaling liabilities.
- Use `context_map` to see how often a symbol's name appears (name frequency,
  not real references; confirm callers with `git grep`). **Signatures with many
  callers are load-bearing**: changing them ripples across the codebase, so the
  bar for getting them right (and for not breaking them) is higher.

## Critical paths
Give auth, payments, data-mutation, APIs, and shared/core components
disproportionate attention - a defect there blasts far past the immediate change.
Routine, low-blast-radius edits can move faster.

## Quick pass vs deep pass
- **Quick pass** (small, low-risk change): intent + correctness + duplication +
  convention check. Minutes.
- **Deep pass** (core infra, new pattern, large or security-sensitive change):
  the full eight pillars + parameter/scaling lens, and read the whole affected
  module - not just the diff. For very large changes, build a `context_map`
  first so you review with the whole structure in view rather than blind.
