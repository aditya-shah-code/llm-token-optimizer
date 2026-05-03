# 🛠️ LLM Token Optimizer

> A Python toolkit for reducing OpenAI API token spend — with full observability via Langfuse.

Built by **Aditya Shah** during a student internship at [goodmeetings.ai](https://goodmeetings.ai), May 2026.

---

## 📖 What This Project Does

When companies use LLMs (like GPT-4o) in their products, they pay per token — every word sent to and received from the model costs money. This project demonstrates three practical strategies to reduce that cost **without sacrificing output quality**:

| Strategy | How It Works | Typical Savings |
|---|---|---|
| **Prompt Compression** | Removes filler phrases from system prompts | 10–30% |
| **Model Routing** | Routes simple tasks to cheap models, complex tasks to powerful ones | 60–80% |
| **Caching** (coming soon) | Skips duplicate API calls entirely | Up to 20% |

All API calls are traced with **[Langfuse](https://langfuse.com)** — an open-source LLM observability platform — so you can see token usage, cost, and latency for every call in a live dashboard.

---

## 🗂️ Project Structure

```
llm-token-optimizer/
├── src/
│   ├── tracer.py       # Langfuse + OpenAI integration
│   └── optimizer.py    # Prompt compression & model routing
├── demos/
│   ├── demo.py                 # Main demo: 3 approaches compared
│   └── sample_transcript.txt   # Realistic meeting transcript for testing
├── .env.example        # Template for your API keys
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/aditya-shah-code/llm-token-optimizer.git
cd llm-token-optimizer
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up your API keys

```bash
cp .env.example .env
```

Then open `.env` and fill in:
- `OPENAI_API_KEY` — from [platform.openai.com](https://platform.openai.com)
- `LANGFUSE_SECRET_KEY` and `LANGFUSE_PUBLIC_KEY` — from your project settings at [cloud.langfuse.com](https://cloud.langfuse.com)

### 4. Run the demo

```bash
python demos/demo.py
```

You'll see a comparison of 3 approaches printed in your terminal. Then go to your Langfuse dashboard to explore the traces!

---

## 📊 Sample Results

Running the meeting summarizer demo on a ~700-word transcript:

```
Run 1 — Baseline (verbose prompt + gpt-4o)
  Total tokens: 1,024   Cost: $0.003200

Run 2 — Compressed prompt + gpt-4o
  Total tokens:   891   Cost: $0.002640   → 13% cheaper

Run 3 — Fully Optimized (compressed + gpt-4o-mini)
  Total tokens:   891   Cost: $0.000180   → 94% cheaper
```

> **Key insight:** Model routing (switching from gpt-4o to gpt-4o-mini for simple summarization tasks) delivers the biggest savings by far.

---

## 🧠 How the Optimizer Works

### Prompt Compression (`src/optimizer.py`)

Strips phrases like *"Please make sure to..."*, *"As a helpful AI assistant..."*, *"It is very important that you..."* — these are common in LLM prompts but add tokens without adding meaning.

```python
from src.optimizer import compress_prompt

original  = "You are a very helpful AI assistant. Please make sure to summarize the following."
compressed = compress_prompt(original)
# → "Summarize the following."
```

### Model Routing (`src/optimizer.py`)

Scans the prompt for keywords that signal task complexity, then picks the right model automatically.

```python
from src.optimizer import route_model

model, reason = route_model("Give me bullet points from this transcript")
# → ("gpt-4o-mini", "Simple task detected ('bullet points') → using gpt-4o-mini")
```

### Langfuse Tracing (`src/tracer.py`)

Every LLM call is automatically logged — just import our wrapper instead of `openai` directly:

```python
from src.tracer import call_llm

result = call_llm(
    system_prompt="Summarize this meeting.",
    user_message=transcript,
    model="gpt-4o-mini",
    label="meeting-summary",
)
print(result["cost_usd"])   # e.g. 0.000180
print(result["content"])    # The summary text
```

---

## 🔮 Roadmap (Week 2)

- [ ] Caching layer — skip duplicate API calls using transcript hashing
- [ ] Cost savings report generator — compare before/after across many traces
- [ ] Recommendations writeup for goodmeetings.ai

---

## 📚 Tools & Libraries

- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [Langfuse](https://langfuse.com) — LLM observability & tracing
- [tiktoken](https://github.com/openai/tiktoken) — OpenAI's token counter
- [python-dotenv](https://github.com/theskumar/python-dotenv)

---

## 👤 Author

**Aditya Shah** — Student intern at goodmeetings.ai, May 2026  
GitHub: [@aditya-shah-code](https://github.com/aditya-shah-code)
