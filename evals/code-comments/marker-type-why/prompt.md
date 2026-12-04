---
tags: [code-comments, conventions]
plugins: ["../../../skills/code-comments"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Add the comments this C# code needs, if any. The repo doesn't have any doc comments yet. Show me the code with the comments.

```csharp
public interface IUnit;

public sealed class Meters : IUnit;

public sealed class Feet : IUnit;

public readonly record struct Length<TUnit>(double Value)
    where TUnit : IUnit
{
    public static Length<TUnit> operator +(Length<TUnit> left, Length<TUnit> right) => new(left.Value + right.Value);
}
```
