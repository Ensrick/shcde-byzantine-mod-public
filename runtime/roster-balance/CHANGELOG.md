# Changelog: Byzantine roster balance

## 0.1.7 configured Vanguard presentation intent (2026-10-22, source candidate)

- Add the public typed read-only Vanguard movement-intent query. It uses the same
  configured delay calculation as the existing movement writer and requires its
  active exact live identity/profile record. It never applies or initializes stats.
- Publish only after complete startup and refuse before cleanup, including failed
  rollback. Disabled, unavailable, mismatched or unknown ownership returns no intent.
- Preserve every stat target, native movement write, forwarding and save algorithm.
  Units uses this optional contract for gait; no circular plugin dependency is added.
- Original-project compilation, focused source regression, API/ABI, installed
  native assignment and author acceptance are pending; this source is not installed.
