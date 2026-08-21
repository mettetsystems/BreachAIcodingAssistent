# filesystem adapter

Resolves the user documents directory with `platformdirs` and exposes `PlatformPathProvider`. Domain and config never hard-code `/home/user`, `C:\\Users\\...`, or `/Users/...`.
