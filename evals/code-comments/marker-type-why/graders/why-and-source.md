---
type: llm
---

PASS if a short comment of 1 to 3 lines on `Length<TUnit>` or `IUnit` says why the unit is a type argument (the compiler rejects adding meters to feet) and points at what the construct is based on, such as phantom types, F# units of measure or Rust's `PhantomData`.
FAIL if the why or the source is missing, if every type or member gets its own comment, or if a comment only repeats what a line of code does.
