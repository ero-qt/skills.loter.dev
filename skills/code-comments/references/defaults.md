# Defaults for new projects

Use these in repos with no precedent of their own. A repo's existing style and its `.editorconfig` always win, and repos differ a lot (member order, widths, test names), so check before applying any line here.

## Any language

- Width: the formatter's default for the language. Without a formatter, code goes to 150 columns and comments to 120. Comments never get a wider limit than code. Markdown prose isn't wrapped at all.
- A file that grows past the size in the skill splits per operation (`*.ReadString.cs`). Related files go in their own folder.
- Functions small, concerns inside them split by blank lines. A blank line follows every closing brace unless another closing brace or a `case` comes next.
- Lists of one kind in their natural order: enum members and native constants by value, struct fields by offset, settings and native methods alphabetically. The fields and constants of a class go by name.
- Sibling entries in a file look exactly the same: same line breaks, same layout, one form for one construct.
- Defaults live where an option is declared, as initializers, not in the code that uses it.
- Generate or derive data instead of keeping it by hand. One source of truth.
- Prefer built-in language and library features and established packages over hand-rolled code, with the same approach across sibling tools. Read a tool's typed output (a JSON flag, an API, a library) instead of matching its text output with a regex.
- One implementation per concept. Code sits in the layer that owns its concern. Engine-agnostic code goes in shared modules.
- `null` means absence everywhere. Invalid combinations should be impossible to build. State is immutable unless it really has to change.
- Trace logs go everywhere behind a level check. An expected exit doesn't log.
- Where the platform's own error is clear, the code lets it through instead of writing its own.
- No member without a caller today or a planned one, but public API and planned members stay.

## C#

- Idiomatic BCL-style C#: simple, single responsibility and composition (as a habit, not a dogma), no hacks.
- A signature stays on 1 line unless it goes past the width. Then it wraps with 1 parameter per line. Primary constructors and positional records always wrap that way, whatever their width. An argument list past the width wraps the same way.
- Members go by kind, then access, then name. The kinds go fields, constructors, properties, indexers, methods, and `readonly` fields come before mutable ones. Test helpers sit at the top of the test class.
- Empty bodies on the declaring line (`: this(...) { }`, `catch (X) { }`). No blank line between a `get` body and its `set`. Braces on switch case bodies. Trailing commas in multi-line lists.
- Primary constructors instead of fields that copy a parameter. `required` instead of a marker attribute. `params ReadOnlySpan<T>` where it saves allocations. Extension methods on the relevant type instead of static helper classes, in a class with the `Extensions` suffix. Flag enums for options that combine. Enum members get explicit values only in a flags enum.
- Text that users read, like messages and command help, goes in a `.resx` file with a generated class, so every message is in 1 place and can be translated.
- Failures through typed results with one named factory per case (`ConfigError.MissingKey(name, section)`), never a bare error string.
- Positive guard for a single call: `if (x?.Flag is true) { x.Call(); }`.
- Doc comments in the BCL voice: "Represents..." or "Provides..." on types, "Initializes a new instance of the `<see cref="X"/>` class." on constructors, "Gets..." or "Gets or sets..." on properties, "Gets a value indicating whether..." on booleans, a verb on methods.
- The body of `<summary>`, `<remarks>`, `<returns>`, `<value>` and `<exception>` goes on its own line, indented 4 spaces, even for one-liners. `<param>` and `<typeparam>` stay on one line. `<remarks>` sits second to last, above `<exception>`.

  ```csharp
  /// <summary>
  ///     Gets the target's process id.
  /// </summary>
  ```

- Overrides get `<inheritdoc/>` plus `<remarks>` for what the implementation adds, with their own summary only on `ToString`, `Equals` and `GetHashCode`. A partial type has its summary on exactly one declaration.
- A blank line goes before a comment inside a body unless the comment opens the block or follows another comment. A comment about a `catch` sits above the `catch` line.
- Tests use `Method_Scenario_Expected` names and expected values inline (`Is.EqualTo(["release", "master"])`), one element per line when long.
- Scratch experiments run as file-based apps (`dotnet run file.cs`), never a new project.

## Rust

- rustdoc conventions: a one-line summary that opens with a verb for functions, then sections.
- Layouts read at several offsets or in several places are `#[repr(C)]` types with offsets from `mem::offset_of!`. A small header read once can use typed chunks (`split_first_chunk::<4>()`) instead. Constants are called by the spec's names.
- Unit tests go in a `tests` module at the end of the file, so they reach private items. Test names are short behavior claims with no leading article.
- `cargo clippy` and `cargo fmt` clean with the repo's features. Use `--offline` so nothing installs silently.

## CI workflows

- Every step has a `name` that is lowercase and starts with a verb (`name: run the tests`).
- Actions are pinned to a full commit hash with the version in a comment (`uses: actions/checkout@<full commit hash> # v4.2.2`).
