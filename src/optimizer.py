"""
optimizer.py
------------
Two token-saving strategies:

1. PROMPT COMPRESSION
   Removes filler words, redundant phrases, and unnecessary whitespace
   from prompts before sending them to the LLM.
   Fewer input tokens = lower cost.

2. MODEL ROUTING
   Decides whether to use an expensive model (gpt-4o) or a cheap one
   (gpt-4o-mini) based on how complex the task appears to be.
   Simple tasks don't need a powerful model!
"""

import re
import tiktoken


# ─────────────────────────────────────────────
# PART 1: PROMPT COMPRESSION
# ─────────────────────────────────────────────

# Words and phrases that rarely add meaning to a prompt
FILLER_PHRASES = [
    r"\bplease\b",
    r"\bkindly\b",
    r"\bcould you\b",
    r"\bwould you\b",
    r"\bi would like you to\b",
    r"\bi want you to\b",
    r"\byou are an? (helpful |expert |experienced |professional |skilled )?assistant\b",
    r"\byour (job|task|goal|role) is to\b",
    r"\bfeel free to\b",
    r"\bdo your best to\b",
    r"\bas (an?|a helpful) (AI|language model|assistant|LLM)\b",
    r"\bit is (very |extremely |absolutely )?(important|critical|essential) that you\b",
    r"\bmake sure (to |that you )?\b",
    r"\bensure that\b",
    r"\bremember to\b",
    r"\bnote that\b",
    r"\bplease note\b",
]

def compress_prompt(text: str) -> str:
    """
    Compress a prompt by removing filler phrases and extra whitespace.

    Args:
        text: The original prompt string.

    Returns:
        A shorter version of the prompt with the same core meaning.
    """
    compressed = text

    # Remove filler phrases (case-insensitive)
    for pattern in FILLER_PHRASES:
        compressed = re.sub(pattern, "", compressed, flags=re.IGNORECASE)

    # Collapse multiple spaces/newlines into one
    compressed = re.sub(r"[ \t]+", " ", compressed)
    compressed = re.sub(r"\n{3,}", "\n\n", compressed)

    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in compressed.splitlines()]
    compressed = "\n".join(line for line in lines if line)  # remove blank lines

    return compressed.strip()


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """Count how many tokens a string uses for a given model."""
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")  # fallback
    return len(encoding.encode(text))


def compression_stats(original: str, compressed: str, model: str = "gpt-4o-mini") -> dict:
    """Return a summary of how much compression was achieved."""
    original_tokens  = count_tokens(original, model)
    compressed_tokens = count_tokens(compressed, model)
    saved = original_tokens - compressed_tokens
    pct   = round(saved / original_tokens * 100, 1) if original_tokens > 0 else 0

    return {
        "original_tokens":   original_tokens,
        "compressed_tokens": compressed_tokens,
        "tokens_saved":      saved,
        "percent_saved":     pct,
    }


# ─────────────────────────────────────────────
# PART 2: MODEL ROUTING
# ─────────────────────────────────────────────

# Tasks that are simple enough for the cheap model
SIMPLE_TASK_KEYWORDS = [
    "summarize", "summary", "bullet points", "list the",
    "extract", "short", "brief", "one sentence", "tldr",
    "key points", "action items", "who said", "what was decided",
]

# Tasks that need the powerful model
COMPLEX_TASK_KEYWORDS = [
    "analyze", "analysis", "compare", "contrast", "evaluate",
    "reasoning", "strategy", "recommend", "pros and cons",
    "detailed report", "in depth", 
    "sentiment", "nuance", "implications",
]

def route_model(prompt: str, default_cheap: str = "gpt-4o-mini",
                default_powerful: str = "gpt-4o") -> tuple[str, str]:
    """
    Decide which model to use based on the prompt content.

    Returns:
        A tuple of (model_name, reason)
    """
    prompt_lower = prompt.lower()

    # Check for signals of complexity first
    for keyword in COMPLEX_TASK_KEYWORDS:
        if keyword in prompt_lower:
            return default_powerful, f"Complex task detected ('{keyword}') → using {default_powerful}"

    # Check for signals of simplicity
    for keyword in SIMPLE_TASK_KEYWORDS:
        if keyword in prompt_lower:
            return default_cheap, f"Simple task detected ('{keyword}') → using {default_cheap}"

    # If unsure, use token count as a tiebreaker:
    # long transcripts with no complexity signal → cheap model is fine
    token_count = count_tokens(prompt)
    if token_count > 1000:
        return default_cheap, f"Long input ({token_count} tokens), no complex signals → using {default_cheap}"

    # Default to cheap model — when in doubt, save money
    return default_cheap, f"No strong signals detected → defaulting to {default_cheap}"
