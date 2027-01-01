"""Run AIDE after pointing its OpenAI client at the injected endpoint.

AIDE hardcodes the public OpenAI base URL for its Responses client, so a
`gpt-*` model would bypass the benchmark proxy. Patch the module global before
importing the runner; Chat Completions already honors OPENAI_BASE_URL.
"""
import os

from aide.backend import backend_openai

backend_openai.OPENAI_BASE_URL = os.environ["OPENAI_BASE_URL"].rstrip("/")

from aide.run import run  # noqa: E402

run()
