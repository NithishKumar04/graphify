```bash
if [ ! -f graphify-out/.graphify_python ]; then
    PYTHON=""
    GRAPHIFY_BIN=$(which graphify 2>/dev/null)
    if [ -n "$GRAPHIFY_BIN" ]; then
        _SHEBANG_LINE=$(head -1 "$GRAPHIFY_BIN" | sed 's/^#![[:space:]]*//')
        _SHEBANG=$(printf '%s\n' "$_SHEBANG_LINE" | sed 's|^.*/env[[:space:]][[:space:]]*||; s|^-S[[:space:]][[:space:]]*||; s|[[:space:]].*$||')
        case "$_SHEBANG" in *[!a-zA-Z0-9/_.@-]*) _SHEBANG="" ;; esac
        [ -z "$_SHEBANG" ] || ! "$_SHEBANG" -c "import graphify" 2>/dev/null || PYTHON="$_SHEBANG"
    else
        _SHEBANG=""
    fi
    if [ -z "$PYTHON" ] && command -v python3 >/dev/null 2>&1 && python3 -c "import graphify" 2>/dev/null; then PYTHON="python3"; fi
    if [ -z "$PYTHON" ] && command -v python >/dev/null 2>&1 && python -c "import graphify" 2>/dev/null; then PYTHON="python"; fi
    if [ -z "$PYTHON" ]; then echo "graphify: could not locate a Python with graphify installed" >&2; exit 1; fi
    mkdir -p graphify-out
    "$PYTHON" -c "import sys; open('graphify-out/.graphify_python', 'w', encoding='utf-8').write(sys.executable)"
fi
```
