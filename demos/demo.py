"""
demo.py
-------
This demo shows all three token optimization strategies in action using a
realistic meeting transcript (the kind goodmeetings.ai processes every day).

It runs FOUR versions of the same task and compares cost + token usage:

  Run 1 — BASELINE:          Verbose prompt + expensive model (gpt-4o), no cache
  Run 2 — COMPRESSED:        Shorter prompt + expensive model (gpt-4o)
  Run 3 — FULLY OPTIMIZED:   Shorter prompt + smart model routing (gpt-4o-mini)
  Run 4 — CACHED:            Same as Run 3, but served from cache — costs $0!

All live API calls are automatically traced in your Langfuse dashboard.
Go to cloud.langfuse.com after running this to see the traces.

Usage:
  python demos/demo.py
"""

import sys
import os

# Make sure Python can find our src/ modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.tracer import call_llm
from src.optimizer import compress_prompt, compression_stats, route_model
from src.cache import call_llm_with_cache, cache_stats


# ─────────────────────────────────────────────
# Load the sample meeting transcript
# ─────────────────────────────────────────────

transcript_path = os.path.join(os.path.dirname(__file__), "sample_transcript.txt")
with open(transcript_path, "r") as f:
    TRANSCRIPT = f.read()


# ─────────────────────────────────────────────
# Define prompts
# ─────────────────────────────────────────────

# BASELINE: The kind of verbose prompt a developer might write without thinking
VERBOSE_SYSTEM_PROMPT = """
You are a very helpful and experienced AI assistant with expertise in business
communications and meeting summarization. Your job is to carefully read the meeting
transcript provided by the user and please make sure to generate a comprehensive
summary. It is very important that you ensure you identify all of the key points
discussed during the meeting. You should also please make sure to note any
decisions that were made and list all action items that were assigned to team
members. Please do your best to be thorough and complete in your response.
Remember to be professional and clear in your writing.
"""

# COMPRESSED: Same meaning, way fewer tokens
COMPRESSED_SYSTEM_PROMPT = compress_prompt(VERBOSE_SYSTEM_PROMPT)


# ─────────────────────────────────────────────
# Helper: pretty-print a result
# ─────────────────────────────────────────────

def print_result(label: str, result: dict):
    from_cache = result.get("from_cache", False)
    cache_tag = "  ⚡ SERVED FROM CACHE" if from_cache else ""
    print(f"\n{'='*60}")
    print(f"  {label}{cache_tag}")
    print(f"{'='*60}")
    print(f"  Model:         {result['model']}")
    print(f"  Input tokens:  {result['input_tokens']:,}")
    print(f"  Output tokens: {result['output_tokens']:,}")
    print(f"  Total tokens:  {result['total_tokens']:,}")
    if from_cache:
        print(f"  Est. cost:     $0.000000 USD  (cache hit — free!)")
    else:
        print(f"  Est. cost:     ${result['cost_usd']:.6f} USD")
    print(f"\n  Summary (first 300 chars):\n")
    snippet = result["content"][:300].replace("\n", " ")
    print(f"    {snippet}...")


def print_savings(baseline: dict, optimized: dict, label: str):
    token_saved = baseline["total_tokens"] - optimized["total_tokens"]
    cost_saved  = baseline["cost_usd"] - optimized["cost_usd"]
    pct_tokens  = round(token_saved / baseline["total_tokens"] * 100, 1)
    pct_cost    = round(cost_saved  / baseline["cost_usd"]    * 100, 1) if baseline["cost_usd"] > 0 else 0

    print(f"\n{'─'*60}")
    print(f"  💰 Savings vs. Baseline  ({label})")
    print(f"{'─'*60}")
    print(f"  Tokens saved: {token_saved:,}  ({pct_tokens}% reduction)")
    print(f"  Cost saved:   ${cost_saved:.6f} USD  ({pct_cost}% reduction)")


# ─────────────────────────────────────────────
# Main demo
# ─────────────────────────────────────────────

def main():
    print("\n🚀  LLM Token Optimizer — Demo")
    print("     Meeting summarization: 4 approaches compared")
    print("     Check cloud.langfuse.com to see live traces!\n")

    # Show prompt compression stats
    stats = compression_stats(VERBOSE_SYSTEM_PROMPT, COMPRESSED_SYSTEM_PROMPT)
    print(f"📝  Prompt Compression:")
    print(f"    Original prompt:   {stats['original_tokens']} tokens")
    print(f"    Compressed prompt: {stats['compressed_tokens']} tokens")
    print(f"    Saved:             {stats['tokens_saved']} tokens ({stats['percent_saved']}%)")

    # Show model routing decision
    routed_model, routing_reason = route_model(VERBOSE_SYSTEM_PROMPT)
    print(f"\n🔀  Model Routing:")
    print(f"    {routing_reason}")

    # Show cache status before we start
    before_stats = cache_stats()
    print(f"\n💾  Cache Status:")
    print(f"    Entries before this run: {before_stats['total_entries']}")

    print("\n⏳  Running 3 live API calls + 1 cache demo...\n")

    # ── RUN 1: Baseline ──────────────────────────────────────────
    print("  [1/4] Baseline (verbose prompt + gpt-4o)...")
    baseline = call_llm(
        system_prompt=VERBOSE_SYSTEM_PROMPT,
        user_message=TRANSCRIPT,
        model="gpt-4o",
        label="baseline-verbose-gpt4o",
    )
    print("  ✓ Done")

    # ── RUN 2: Compressed prompt, same model ─────────────────────
    print("  [2/4] Compressed prompt + gpt-4o...")
    compressed_result = call_llm(
        system_prompt=COMPRESSED_SYSTEM_PROMPT,
        user_message=TRANSCRIPT,
        model="gpt-4o",
        label="compressed-prompt-gpt4o",
    )
    print("  ✓ Done")

    # ── RUN 3: Compressed + routed model — also saves to cache ───
    print(f"  [3/4] Compressed prompt + {routed_model} (auto-routed) + saving to cache...")
    optimized, cache_hit_3 = call_llm_with_cache(
        system_prompt=COMPRESSED_SYSTEM_PROMPT,
        user_message=TRANSCRIPT,
        model=routed_model,
        label="fully-optimized-cached",
        call_llm_fn=call_llm,
    )
    print(f"  ✓ Done  (cache hit: {cache_hit_3})")

    # ── RUN 4: Same call again — should hit the cache! ────────────
    print(f"  [4/4] Same call again — served from cache...")
    cached_result, cache_hit_4 = call_llm_with_cache(
        system_prompt=COMPRESSED_SYSTEM_PROMPT,
        user_message=TRANSCRIPT,
        model=routed_model,
        label="fully-optimized-cached",
        call_llm_fn=call_llm,
    )
    print(f"  ✓ Done  (cache hit: {cache_hit_4})")

    # ── Print results ─────────────────────────────────────────────
    print_result("RUN 1 — BASELINE (verbose prompt + gpt-4o)", baseline)
    print_result("RUN 2 — COMPRESSED PROMPT (+ gpt-4o)", compressed_result)
    print_result(f"RUN 3 — FULLY OPTIMIZED (+ {routed_model})", optimized)
    print_result(f"RUN 4 — CACHED (+ {routed_model})", cached_result)

    # ── Print savings ─────────────────────────────────────────────
    print_savings(baseline, compressed_result, "Prompt compression only")
    print_savings(baseline, optimized,         "Prompt compression + model routing")
    print_savings(baseline, cached_result,     "Prompt compression + model routing + cache")

    # ── Final summary ─────────────────────────────────────────────
    api_cost = baseline["cost_usd"] + compressed_result["cost_usd"] + optimized["cost_usd"]
    print(f"\n{'='*60}")
    print(f"  Total spent on live API calls: ${api_cost:.6f} USD")
    print(f"  Cost of Run 4 (cached):        $0.000000 USD  ← 100% free")
    print(f"  Check your Langfuse dashboard for full trace details.")

    after_stats = cache_stats()
    print(f"\n  💾  Cache now has {after_stats['total_entries']} entr{'y' if after_stats['total_entries'] == 1 else 'ies'} stored.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
