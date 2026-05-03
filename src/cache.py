"""
cache.py
--------
A simple caching layer for LLM calls.

The big idea:
  If we've already summarized this exact transcript before, why pay for it again?
  We save the result the first time, and return it instantly (for free) next time.

How it works:
  1. We convert the transcript into a short "fingerprint" called a hash.
     The same text always produces the same hash. Different text = different hash.
  2. Before making an API call, we check if that hash is already in our cache file.
  3. If YES  → return the saved result immediately. Cost: $0.
  4. If NO   → make the API call, save the result, return it.

Real-world relevance:
  goodmeetings.ai found that ~18% of summarization requests are near-duplicates
  (users refreshing, re-running, or re-sharing the same meeting).
  Caching those saves 18% of API costs with zero impact on quality.
"""

import os
import json
import hashlib
from datetime import datetime


# Where we store the cache — a simple JSON file in the project folder
CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "cache_store.json")


def _load_cache() -> dict:
    """Load the cache from disk. Returns empty dict if file doesn't exist yet."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_cache(cache: dict):
    """Save the cache to disk."""
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


def make_cache_key(system_prompt: str, user_message: str, model: str) -> str:
    """
    Create a unique fingerprint for a specific combination of
    prompt + message + model. Same inputs → same key, every time.
    """
    combined = f"{model}||{system_prompt.strip()}||{user_message.strip()}"
    return hashlib.sha256(combined.encode()).hexdigest()


def get_cached_result(system_prompt: str, user_message: str, model: str) -> dict | None:
    """
    Check if we have a cached result for this exact call.

    Returns the cached result dict if found, or None if not cached yet.
    """
    cache = _load_cache()
    key = make_cache_key(system_prompt, user_message, model)
    entry = cache.get(key)
    if entry:
        return entry["result"]
    return None


def save_to_cache(system_prompt: str, user_message: str, model: str, result: dict):
    """
    Save an LLM result to the cache so future identical calls can skip the API.
    """
    cache = _load_cache()
    key = make_cache_key(system_prompt, user_message, model)
    cache[key] = {
        "result":     result,
        "saved_at":   datetime.now().isoformat(),
        "model":      model,
        "tokens":     result.get("total_tokens", 0),
    }
    _save_cache(cache)


def call_llm_with_cache(system_prompt: str, user_message: str, model: str,
                        label: str, call_llm_fn) -> tuple[dict, bool]:
    """
    Try the cache first. If no hit, make a real API call and cache the result.

    Args:
        system_prompt: The system instructions.
        user_message:  The user input / transcript.
        model:         The model to use if we need to call the API.
        label:         A name for this call (used in Langfuse).
        call_llm_fn:   The actual call_llm function from tracer.py.

    Returns:
        A tuple of (result_dict, cache_hit)
        cache_hit is True if we served from cache (free!), False if we called the API.
    """
    # Check cache first
    cached = get_cached_result(system_prompt, user_message, model)
    if cached:
        # Return cached result with cost set to 0 — we didn't pay for this!
        cached_copy = cached.copy()
        cached_copy["cost_usd"] = 0.0
        cached_copy["from_cache"] = True
        return cached_copy, True

    # Cache miss — make the real API call
    result = call_llm_fn(
        system_prompt=system_prompt,
        user_message=user_message,
        model=model,
        label=label,
    )
    result["from_cache"] = False

    # Save to cache for next time
    save_to_cache(system_prompt, user_message, model, result)
    return result, False


def cache_stats() -> dict:
    """Return a summary of what's currently in the cache."""
    cache = _load_cache()
    if not cache:
        return {"total_entries": 0, "total_tokens_saved": 0}

    total_tokens = sum(entry.get("tokens", 0) for entry in cache.values())
    return {
        "total_entries":      len(cache),
        "total_tokens_saved": total_tokens,
    }
