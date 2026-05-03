"""
tracer.py
---------
Wraps OpenAI API calls with Langfuse tracing so every prompt, response,
token count, and cost gets logged automatically to your Langfuse dashboard.

How it works:
  - We use Langfuse's drop-in OpenAI wrapper.
  - Just import `openai` from this file instead of directly from `openai`.
  - Everything else in your code stays the same!
"""

import os
from dotenv import load_dotenv
from langfuse.openai import openai  # This is the magic line — same API, auto-traced!
from langfuse import Langfuse

# Load environment variables from .env file
load_dotenv()

# Validate that all required keys are present
def check_env():
    required = ["OPENAI_API_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_PUBLIC_KEY"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise EnvironmentError(
            f"Missing environment variables: {', '.join(missing)}\n"
            "Make sure you copied .env.example to .env and filled in your keys."
        )

check_env()

# This is the traced OpenAI client — use it exactly like the normal openai library
traced_openai = openai

# Langfuse client for manual logging if needed
langfuse_client = Langfuse(
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    host=os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"),
)


def call_llm(system_prompt: str, user_message: str, model: str = "gpt-4o-mini",
             label: str = "llm-call", max_tokens: int = 600) -> dict:
    """
    Make a traced LLM call and return the response + token usage.

    Args:
        system_prompt: The system instructions for the model.
        user_message:  The user's input (e.g., meeting transcript).
        model:         Which OpenAI model to use.
        label:         A tag that shows up in Langfuse to identify this call.
        max_tokens:    Hard cap on output length. Prevents runaway long responses
                       that waste tokens. 600 is plenty for a meeting summary.

    Returns:
        A dict with 'content', 'input_tokens', 'output_tokens', 'total_tokens', 'cost_usd'
    """
    response = traced_openai.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message},
        ],
        name=label,        # This label appears in your Langfuse dashboard
        max_tokens=max_tokens,  # Cap output to control costs
    )

    usage = response.usage
    cost = estimate_cost(model, usage.prompt_tokens, usage.completion_tokens)

    return {
        "content":       response.choices[0].message.content,
        "input_tokens":  usage.prompt_tokens,
        "output_tokens": usage.completion_tokens,
        "total_tokens":  usage.total_tokens,
        "cost_usd":      cost,
        "model":         model,
    }


# Cost per 1000 tokens (in USD) — update these if OpenAI changes pricing
MODEL_COSTS = {
    "gpt-4o": {
        "input":  0.0025,   # $2.50 per 1M input tokens
        "output": 0.010,    # $10.00 per 1M output tokens
    },
    "gpt-4o-mini": {
        "input":  0.00015,  # $0.15 per 1M input tokens
        "output": 0.0006,   # $0.60 per 1M output tokens
    },
}

def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate the cost in USD for a given model and token counts."""
    if model not in MODEL_COSTS:
        return 0.0  # Unknown model — can't estimate
    rates = MODEL_COSTS[model]
    cost = (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1000
    return round(cost, 6)
