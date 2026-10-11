## 1.0.0.3 (2026-10-11) — candidate

- Transfer SDK instance cleanup from transient plugin-shell destruction to a
  separate hidden persistent owner’s application quit or actual destruction.
- Preserve immediate initialization, native/API bodies and original cleanup
  operations. Refuse post-stop/duplicate startup; serialize callback cleanup.
- Keep bounded lifecycle/mapper diagnostics, with explicit shell versus owner
  cleanup phases. Add actual failed-baseline RED and candidate lifecycle GREEN.

Assembly identity remains unsigned1.0.0.0; BepInEx plugin version is1.0.0.3.
Installation and live acceptance are recorded separately by root.
