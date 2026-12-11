# Software Design Lens (Ousterhout)

The design half of a review: not "is it correct?" but "does this make the system
harder for the next developer to understand and change?". Based on *A Philosophy
of Software Design*, John Ousterhout (2018). Read it when designing a
module, API or service, when a review finding is about structure rather than a
defect, or when someone asks "how should I organize this?".

## Table of contents
1. [Source honesty](#source-honesty)
2. [The one question](#the-one-question)
3. [Red flags](#red-flags)
4. [Modules and interfaces](#modules-and-interfaces)
5. [Errors and special cases](#errors-and-special-cases)
6. [Designing something new](#designing-something-new)
7. [Comments, names, obviousness](#comments-names-obviousness)
8. [Where this lens meets the rest of the skill](#where-this-lens-meets-the-rest-of-the-skill)
9. [Applied to services and APIs](#applied-to-services-and-apis)

## Source honesty
- Cite chapters as "(Ousterhout, ch. N)". Numbers below follow the first edition
  (2018); if the user cites another edition, check before matching numbers.
- Mark anything that extends the book to services, HTTP APIs or idempotency as
  **(application)**. The book says "module" includes services and subsystems; the
  specific advice in the last section is extrapolation, not the book.
- Never invent a page number or a long quote. Asked for a page, say there is no
  reliable page number and give the chapter. Paraphrase; quote only a few words.

## The one question
Judge every design choice by: **does this reduce or increase the complexity the
next developer faces?** (ch. 2). Complexity is whatever makes a system hard to
understand or modify. It is easier to see as a reader than as the author.
Line count is not the measure: sometimes more lines make the system simpler.

Name the cost in every design finding, so it reads as a cost and not a taste:
- **Symptoms:** *change amplification* (a simple change touches many places),
  *cognitive load* (how much you must know to do the task), *unknown unknowns*
  (you can't tell what must change; the worst of the three).
- **Causes:** *dependencies* (code that can't be understood or changed alone) and
  *obscurity* (important information that isn't obvious).

Complexity is incremental: hundreds of small dependencies and obscurities, never
one big mistake (ch. 2). Working code is not enough (ch. 3): ask for the small
design investment now, never a rewrite.

## Red flags
| Flag | Diagnostic question | Ch. |
|---|---|---|
| Shallow Module | Is the interface much simpler than what it hides? If not, it's shallow. | 4 |
| Information Leakage | Does the same design decision (format, protocol, rule) live in more than one module? | 5 |
| Temporal Decomposition | Is the code split by execution order (read, process, write) instead of by knowledge? | 5 |
| Overexposure | Does using the common case force callers to learn about rare features? | 5 |
| Pass-Through Method | Does the method only forward to another with a near-identical signature? | 7 |
| Repetition | Is a nontrivial block repeated? (`dup_scan` finds it) | 9 |
| Special-General Mixture | Is special-purpose code tangled into a general mechanism? | 6, 9 |
| Conjoined Methods | Can you understand one method without reading the other? | 9 |
| Comment Repeats Code | Does the comment say only what the next line already says? | 13 |
| Implementation Documentation Contaminates Interface | Does the interface comment describe how, not what? | 13 |
| Vague Name | Is the name imprecise (`data`, `status`, `count`, `flag`)? | 14 |
| Hard to Pick Name | Is a simple, precise name hard to find? The thing probably lacks a clean design. | 14 |
| Hard to Describe | Does a complete interface comment have to be long? | 15 |
| Nonobvious Code | Can a reader understand it on a quick read? | 18 |

## Modules and interfaces
A module is anything with an interface and an implementation: function, class,
package, service (ch. 4). The interface has a formal part (signature, types,
errors) and an informal part (behavior, call order, constraints) that only a
comment can carry.

- **Deep modules (ch. 4).** Lots of functionality behind a simple interface
  (Unix file I/O: five calls hiding a file system). A shallow module costs as
  much to learn as it saves. *Classitis*, many tiny classes each with its own
  interface, adds that cost up across the system.
- **The common case must be simple (ch. 4).** Rare options can exist, but the
  default does the right thing without being asked.
- **Information hiding (ch. 5).** Each module encapsulates a few design
  decisions. Leakage through a back door (two modules that both know a file
  format without it being in any interface) is worse than leakage through an
  interface, because nobody sees it. Fix by merging the two, or by pulling the
  shared knowledge into one module with a simple interface.
- **Decompose by knowledge, not by time (ch. 5).** A reader and a writer of the
  same format belong together.
- **Don't expose representation (ch. 5).** `getParams()` returning the internal
  map leaks it and imposes a rule on callers ("don't mutate"); `getParameter(name)`
  hides it.
- **Somewhat general-purpose (ch. 6).** Functionality for today's need, interface
  general enough for several uses. Ask: what is the simplest interface that covers
  all current needs? In how many situations will this method be used? Is it easy
  to use for today's need? A `backspace()` in a text class ties the class to the
  UI; `delete(start, end)` does not. Too general is also wrong: an API that makes
  today's caller write loops around it has gone too far.
- **Different layer, different abstraction (ch. 7).** Pass-through methods mean
  responsibilities overlap. Options: expose the lower layer, redistribute the
  work, or merge. Duplicate signatures are fine for a dispatcher or for several
  implementations of one interface. Decorators tend to be shallow; before adding
  one, consider putting the feature in the base class or the caller.
- **Pass-through variables (ch. 7):** a value threaded through methods that don't
  use it. A context object helps, but it turns into a grab bag without discipline.
- **Pull complexity down (ch. 8).** If complexity is unavoidable and belongs to
  the module's job, the module handles it, not every caller. A simple interface
  matters more than a simple implementation. Before adding a config parameter,
  ask whether the caller really knows a better value than the module can compute.
  Only worth it when the complexity is related to the module's purpose and it
  simplifies the interface.
- **Together or apart (ch. 9).** Join when parts share information, when joining
  simplifies the interface, or when it removes duplication. Separate general-
  purpose from special-purpose code. **Length alone is not a reason to split a
  method:** split only if the result is simpler (a general-purpose child, or two
  methods each simpler and used independently). A model that always holds a
  selection, sometimes empty, removes a whole class of `if`.

## Errors and special cases
Exceptions are part of the interface, propagate across levels, and their
handlers rarely run, so they are where bugs hide (ch. 10). Before adding an
exception, a guard branch or a special-case `if`, try these in order:

1. **Define the error out of existence.** Change the semantics so the condition
   isn't an error: "delete X" becomes "make sure X doesn't exist"; a substring
   call returns whatever overlaps the range. A sign it's needed: every caller
   wraps the call in an empty `catch`.
2. **Mask it low.** Handle it at a low level so callers never see it (TCP
   retransmits lost packets).
3. **Aggregate it.** Let many errors rise to one handler (a request dispatcher
   that turns any "missing parameter" into one error response).
4. **Just crash** when the error is rare and there is no sensible recovery
   (out of memory, corrupted internal state). Depends on the application.

Limits the book sets: hide only what doesn't matter outside. Something callers
need to know (a lost network message, a failed write) must be exposed. Programming
errors and broken internal contracts should surface, not be masked. This lens
reduces *needless* exceptions; it never excuses swallowing a real failure (see
pillar 2 of the checklist).

## Designing something new
For a new module, API or service boundary:
1. List the design decisions each part will hide, not the steps of execution.
2. **Design it twice (ch. 11).** Sketch two or three radically different
   interfaces. Compare ease of use for callers, simplicity, generality and
   efficiency. Combine into a third if that's better. An hour or two for a class.
3. Run the general-purpose questions (ch. 6) on the winner.
4. **Write the interface comment before the body (ch. 15).** If it comes out long
   or hard to write, the abstraction is wrong: fix the design, not the comment.
5. Decide errors with the four techniques above.
6. Deliver: options compared in a short table, the recommendation and why, the
   interface sketch with its comment, the risks.

For performance-driven design (ch. 20): measure before changing, prefer a
fundamental change (cache, algorithm, data structure), and as a last resort
design around the critical path: the least code that must run in the common case.

## Comments, names, obviousness
- **Comments carry what code can't (ch. 12-13):** units, inclusive or exclusive
  bounds, what `null` means, who frees a resource, invariants, why a decision was
  made. Interface comments describe the abstraction; implementation comments say
  what and why, not how. Cross-module decisions go in one findable place with a
  pointer from the code.
- **Modifying code (ch. 16):** leave the design a little better around what you
  touch, without widening the diff beyond the request; keep comments next to the
  code; re-read the diff to check every comment is still true.
- **Names (ch. 14):** precise (`activeIndexletCount`, not `getCount`), consistent
  (one name, one meaning; a real bug in the book came from `block` meaning both a
  file block and a disk block), booleans as predicates (`cursorVisible`, not
  `blinkStatus`). The project's naming convention wins over the book's taste.
- **Consistency (ch. 17):** "when in Rome", follow the existing pattern; change a
  convention only with new information and by updating every use. Don't force
  sameness on things that are really different.
- **Obvious code (ch. 18):** design for reading, not writing. Generic containers
  (`Pair`, `Tuple`, `[a, b]` returned from a function) hide meaning: prefer a
  named type. Event handlers need a comment saying when they run.

## Where this lens meets the rest of the skill
- **DRY (pillar 5):** same direction. The book's fix is often "merge" rather than
  "extract a helper": a shared helper with a complex signature is a new shallow
  module.
- **Single responsibility and function length (pillar 6):** don't split a cohesive
  method or class just to make it small. Splitting creates interfaces; each must
  earn its cost.
- **Missing error handling (AI failure mode #3):** both apply. First ask whether
  the error should exist at all; if it should, it must be handled or propagated,
  never swallowed.
- **Severity:** design findings are usually should-fix, not blocking. Leakage that
  already caused or will cause a defect (two sides parsing the same format
  differently) is blocking.
- **Posture:** for a design finding, state the flag, where, the cost (symptom),
  the chapter and the question the author must answer. Offer the smallest
  investment that reduces complexity, never a rewrite the user didn't ask for.
- **Opinions left out on purpose:** the book's views on TDD and on getters and
  setters are the author's opinions, not review rules here. Follow the project.

## Applied to services and APIs
**(application, not the book)** The same questions, one level up:
- Draw service and package boundaries around hidden knowledge, not around nouns
  or pipeline steps. Two services that both parse the same payload format leak it.
- Many tiny services or packages, each with its own interface and deploy, is
  classitis at system scale: does each boundary hide enough to pay for itself?
- A layer or service that only forwards (gateway adding nothing, controller →
  service → repository with identical signatures) is a pass-through at system
  scale. Ask what abstraction it adds.
- Public API contract: simple common case, defaults that do the right thing, no
  internal representation in the payload, few error kinds.
- Idempotent operations ("ensure absent", upsert) are how a network API defines
  errors out of existence: a retried request is not an error.
- In integrations, decide on purpose what to mask (retry inside the client), what
  to aggregate (one error handler at the edge) and what to expose (anything the
  caller must act on).
