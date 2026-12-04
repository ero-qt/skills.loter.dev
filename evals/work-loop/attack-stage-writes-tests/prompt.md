---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

This is an M commit and the red, implement and green stages are done. Run the attack tests stage on the staged change below yourself, by its brief, and give me the tests you'd add as code, each with the angle it comes from.

```diff
diff --git a/settings.py b/settings.py
new file mode 100644
--- /dev/null
+++ b/settings.py
@@ -0,0 +1,22 @@
+import json
+import os
+
+
+class Settings:
+    def __init__(self, path: str):
+        self.path = path
+        self._cache = None
+        self._mtime = None
+
+    def get(self, key: str) -> str:
+        if not isinstance(key, str):
+            raise TypeError("key must be a string")
+        if self._cache is None:
+            with open(self.path, encoding="utf-8") as file:
+                self._cache = json.load(file)
+            self._mtime = os.path.getmtime(self.path)
+        return self._cache[key]
+
+    def set(self, key: str, value: str) -> None:
+        with open(self.path, "w", encoding="utf-8") as file:
+            json.dump({**self._cache, key: value}, file)
```
