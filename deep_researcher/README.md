# Deep Researcher

LangGraph powered workflow that researches a topic, drafts slide content, and renders a PowerPoint deck using a provided template.

## Features
- Supervisor / researcher multi-agent workflow built with LangGraph.
- Web search via Tavily with chunking, embedding based re-ranking, and stitched summaries.
- PowerPoint generation using `python-pptx`, including introduction, body slides, conclusion, and references.
- Configurable Azure OpenAI deployments and template/output paths through environment variables.

## Project Layout
```
.
├── Design-1.pptx                 # Default slide template
├── README.md
├── deep_researcher.py            # CLI entry point
└── deep_researcher/              # Python package
    ├── __init__.py
    ├── clients.py                # Azure OpenAI client factories
    ├── config.py                 # Settings and environment loading
    ├── graph.py                  # LangGraph workflow assembly
    ├── main.py                   # Async runner + CLI plumbing
    ├── models.py                 # Pydantic models and state definitions
    ├── powerpoint.py             # PowerPoint generation helpers
    ├── prompts.py                # Supervisor & researcher prompt templates
    └── search.py                 # Tavily integration and result processing
```

## Getting Started

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment**

   Create a `.env` file (or export variables directly) containing:

   ```env
   AZURE_OPENAI_API_KEY=...
   AZURE_OPENAI_ENDPOINT=...
   AZURE_OPENAI_VERSION=...
   AZURE_GPT41_MODEL=...
   AZURE_OPENAI_EMBEDDINGS_MODEL=...
   # Optional overrides
   # DEEP_RESEARCHER_TEMPLATE_PATH=./Design-1.pptx
   # DEEP_RESEARCHER_OUTPUT_PATH=./output.pptx
   ```

   Ensure your Tavily API key is available through its standard environment variable (see Tavily docs).

3. **Run the workflow**

   ```bash
   python deep_researcher.py "Compare building vs buying decision for an LLM"
   ```

   The workflow prints a short summary to the console and writes the rendered deck to `output.pptx` (path configurable via `DEEP_RESEARCHER_OUTPUT_PATH`).

## Development Notes
- The project expects Python 3.11 or newer.
- The Langfuse `observe` decorator remains in place; provide the required Langfuse configuration if you want tracing.
- The default PowerPoint template is `Design-1.pptx` in the repository root. Replace or override via environment variable as needed.
- To integrate with other search providers or modify prompts, adjust `search.py` and `prompts.py` respectively.

## License

Internal project – update with the appropriate license text before publishing publicly.

