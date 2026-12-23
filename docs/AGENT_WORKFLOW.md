# From an idea to a pixel-art game brief

PixelForge is the development agent; the Phaser starter is a project scaffold,
not PixelForge itself. Use the agent with a local compatible model or your own
configured provider. `init` does not need a model. `ask` does.

Create a clean project or use a copy of an existing one. For example:

```sh
pixelforge init --engine phaser --name "Seed Catcher" --output ./seed-catcher
```

If the project has constraints, put them in `PROJECT_NOTES.md` inside that
project. For this example you could write: “Keyboard and touch; a 16×16 tile
grid.” Point the agent at that context and ask for a specific deliverable:

```sh
pixelforge ask --workspace ./seed-catcher --prompt 'Make a small pixel-art game about catching falling seeds in a basket. Read PROJECT_NOTES.md first. Before coding, write a short game brief to docs/GAME_BRIEF.md with the core loop, controls, visual limits, and acceptance checks. Do not edit game code.'
```

If you don't have project notes, omit the sentence asking to read them.
This is an ordinary `ask` instruction, not a separate plan mode or a guarantee
that the model will comply. Review the brief and any workspace changes before
asking for implementation. A useful brief could specify:

- **Core loop:** catch a seed for one point; three missed seeds end the round.
- **Controls:** the Left and Right keys and two touch buttons move the basket;
  a visible restart action resets score and misses.
- **Pixel art:** use original sprites on a 16×16 grid; keep basket and seeds
  recognizable by shape.
- **Acceptance checks:** a catch adds exactly one point; the third miss ends
  the round; restart resets both counters; test movement with keys and touch.

Keep the next `ask` focused on the approved slice and inspect the actual project
diff. A written brief is not code, and a successful file write or static project
check is not a playable build.

## Test the route without a model

The development regression below scripts one provider conversation so it can
test the real CLI, request serialization, workspace tools, and compact trace
without opening a connection or requiring a key, service, Node.js, or browser:

```sh
python -m pytest tests/test_agent_brief_workflow.py
```

It checks that the example pitch reaches the provider adapter, that the tools
read notes and write and read back a brief, and that the source is unchanged.
It does not test any real model's answers, compliance, or game quality.
