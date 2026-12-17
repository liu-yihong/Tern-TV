import pathlib
p = pathlib.Path('tern-tv/verification/phase0-results.md')
s = p.read_text(encoding='utf-8')
old_s7 = [l for l in s.splitlines() if l.startswith('| **S7**')][0]
new_s7 = '| **S7** memory / CPU | **PASS (10-cycle plateau)** | Idle: ~**1.0%** one core, RSS 51.9 MB. 1080p H.264 playback: ~**68.3%** one core, RSS 95.7–99.9 MB. After stop: ~1.5%, RSS 101–102 MB. First 5-cycle soak looked like growth (87→121 MB); a longer **10-cycle soak** (1.5 s play, 0.3 s gap) went 83.3 → 109.2 → 117.1 → 118.7 MB and then stayed **118.7–118.8 MB** for the remaining cycles and the 5 s wait — a plateau, not an unbounded leak, at ~119 MB steady-state. No OSD in this soak. |'
s = s.replace(old_s7, new_s7, 1)
s = s.replace('The report\'s gate — S1, S2 and S4 pass — is **met with the above settings**. The architecture (stock mpv + Lua UI, software decode) is viable. Before/at the start of Phase 1, investigate the RSS growth (longer soak; check whether it plateaus with repeated loadfile/stop; consider explicit cache/player sub-options).', 'The Phase 0 gate is **met** (S1, S2, S4; S5/S6/S7 now pass with the settings above). The architecture (stock mpv + Lua UI, software decode) is viable. S7 shows a warm-up to ~119 MB steady state after ~4 cycles (up from 52 MB idle) — acceptable to proceed, but monitor memory in Phase 1.')
s = s.replace('- S7: longer soak / profile of the RSS slope (and whether `cache=no` / `--cache-secs` / buffer settings reduce it).\n', '')
s = s.replace('- S4b: define a single gptokeyb keyboard map that works for both list and playback states; confirm with `gptokeyb`. ', '- S4b (design): use ONE static gptokeyb map (the list-mode map: A→c, B→x, X→p, Y→f, START→q, SELECT→z, L1→l, R1→r, L2→v, R2→b, d-pad arrows) and dispatch keys in Lua by state (list / playing / dialog). Playback actions like next line, prev/next channel now come from Lua instead of separate F-keys; no gptokeyb swap. Physical gamepad–gptokeyb end-to-end is assumed from the existing mapping, not re-tested with a controller; uinput keyboard → mpv was tested in S4.')
p.write_text(s, encoding='utf-8', newline='\n')
q = pathlib.Path('tern-tv/docs/phase-0.md'); t = q.read_text(encoding='utf-8')
t = t.replace('**Status (2026-12-15):** S1–S6 pass (S5 needs `--ytdl=no`); S7 partial — 5-cycle RSS growth is open. Gate S1/S2/S4 met → architecture viable. Details: `../verification/phase0-results.md`.', '**Status (2026-12-15):** Phase 0 complete — S1–S7 pass (S5 requires `--ytdl=no`). S7: RSS plateaus at ~119 MB after ~4 cycles in a 10-cycle soak. Gate met → architecture viable. Details: `../verification/phase0-results.md`.')
q.write_text(t, encoding='utf-8', newline='\n')
r = pathlib.Path('tern-tv/README.md'); u = r.read_text(encoding='utf-8')
u = u.replace('**Status: Phase 0 spike complete (gate met)** — not an app yet; no device deployment of Tern TV. S1–S6 pass (S5 requires `--ytdl=no`); S7 memory soak still open — see `verification/phase0-results.md`.', '**Status: Phase 0 complete (gate met)** — not an app yet; no device deployment of Tern TV. S1–S7 pass (S5 requires `--ytdl=no`; S7 RSS plateaus ~119 MB after ~4 cycles). Next: Phase 1 Lua app.')
r.write_text(u, encoding='utf-8', newline='\n')
print('phase0 results updated for 10-cycle plateau')
