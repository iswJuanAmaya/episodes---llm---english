# Episode Vocabulary Analyzer

Fetches TV episode scripts and identifies difficult vocabulary for B1 Spanish speakers.

## How it works

1. **Reads** an episode URL from a JSON file
2. **Fetches** the script from subslikescript.com
3. **Analyzes** each line with GPT-4 to flag unknown words (slang, phrasal verbs, cultural references)
4. **Generates** a markdown study sheet with flagged lines highlighted

## Files

- `episodes_llm.py` — main script
- `episodes.json` / `friends_episodes.json` — episode URLs
- `study_sheet.md` — output (generated)

## Run

```bash
python episodes_llm.py
```

Edit `friends` and `episode` in `main()` to change the episode.