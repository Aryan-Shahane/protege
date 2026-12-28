"""The AI boundary.

Every model call in the app goes through get_ai(). AI_PROVIDER=mock (the
default) uses the rule-based stand-ins in mock_ai.py. AI_PROVIDER=azure is
where Azure OpenAI plugs in; it isn't connected yet.
"""
import os

import mock_ai


class MockAI:
    name = "mock"

    def extract_concepts(self, pages):
        return mock_ai.extract_concepts(pages)


class AzureOpenAI:
    name = "azure"

    def __init__(self):
        missing = [k for k in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_DEPLOYMENT") if not os.environ.get(k)]
        if missing:
            raise RuntimeError(f"AI_PROVIDER=azure needs {', '.join(missing)}. Use AI_PROVIDER=mock to run without keys.")

    def __getattr__(self, item):
        raise NotImplementedError("The Azure OpenAI provider isn't implemented yet. Use AI_PROVIDER=mock.")


def get_ai():
    provider = os.environ.get("AI_PROVIDER", "mock").lower()
    return AzureOpenAI() if provider == "azure" else MockAI()
