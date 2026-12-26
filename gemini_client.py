import os
import time
import random

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

client = None

if API_KEY:
    client = genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(timeout=30000)
    )

MODEL_NAME = "gemini-2.5-flash"

# Maximum retries after the first attempt
MAX_RETRIES = 4

# Temporary errors that may succeed on retry
RETRYABLE_ERRORS = (
    "429",
    "500",
    "502",
    "503",
    "504",
    "RESOURCE_EXHAUSTED",
    "UNAVAILABLE",
    "INTERNAL",
    "DEADLINE_EXCEEDED",
    "TOO MANY REQUESTS",
    "HIGH DEMAND"
)


def is_retryable_error(error):

    error_message = str(error).upper()

    status_code = getattr(error, "code", None)
    status_code = str(status_code).upper()

    return (
        any(code in error_message for code in RETRYABLE_ERRORS)
        or any(code in status_code for code in RETRYABLE_ERRORS)
    )


def ask_gemini(prompt: str) -> str:

    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Create a .env file in the "
            "project root and set GEMINI_API_KEY."
        )

    start_time = time.time()

    for attempt in range(MAX_RETRIES + 1):

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if not response.text:
                raise ValueError(
                    "Gemini returned an empty response."
                )

            elapsed_time = time.time() - start_time

            print(
                f"Gemini response time: {elapsed_time:.2f} seconds"
            )

            return response.text

        except Exception as error:

            if not is_retryable_error(error):
                print(f"Non-retryable Gemini error: {error}")
                raise

            if attempt == MAX_RETRIES:

                elapsed_time = time.time() - start_time

                print(
                    f"Gemini failed after {elapsed_time:.2f} seconds"
                )

                raise

            wait_time = min(2 ** (attempt + 1), 20)
            wait_time += random.uniform(0, 1)

            print(
                f"Gemini attempt {attempt + 1} failed: {error}"
            )

            print(
                f"Retrying in {wait_time:.1f} seconds..."
            )

            time.sleep(wait_time)

    raise RuntimeError("Gemini evaluation failed.")