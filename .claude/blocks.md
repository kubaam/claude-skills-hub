# Blocks: any-AI automation at full quality (weak models write only a small enum brief; code does the craft)
<!-- owner: any -->
- [x] B11 brief schema + validator (stickstudio/brief.py) | test: python tests/test_brief.py | commit: 2504c307
- [x] B12 compose: brief -> full film spec | test: python tests/test_brief.py | commit: 2504c307
  Done: explicit insert lenses; subject_visible + frame_detail gates; framing-guard 1.9 mm lens bug fixed
- [x] B13 fact gate: fetch sources, verify quote + numbers, 2 domains per fact | test: python tests/test_brief.py | commit: 2504c307
- [x] B14 auto pipeline + LLM backends, hill-climbing rewrite, `studio.py auto` | test: python tests/test_auto.py | commit: 2504c307
  Done: live fast-model runs pass (Emu War, Molasses); repair mode maps near-miss enums
- [ ] B15 docs (SKILL.md, any-ai-prompt.md weak-AI mode) + full render of a weak-model film | test: python tests/test_studio.py | files: SKILL.md, references/*
