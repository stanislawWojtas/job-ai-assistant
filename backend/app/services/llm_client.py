from typing import NamedTuple

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.core.constants import LLM_MODEL, LLM_REASONING_EFFORT, LLM_TEMPERATURE, LLM_TIMEOUT_SECONDS


class LLMNotConfigured(Exception):
    pass


class LLMRequestFailed(Exception):
    pass


class LLMResult[T: BaseModel](NamedTuple):
    parsed: T
    model: str
    input_tokens: int
    output_tokens: int


class LLMClient:
    """
    The only code that knows the LLM provider (OpenAI). Callers pass the prompts and a Pydantic schema and get
    an object of that schema back (Structured Outputs), so the provider can change here alone and tests can
    replace this class with a fake.
    """

    def __init__(self, api_key: str | None):
        self.api_key = api_key

    def generate[T: BaseModel](self, system_prompt: str, user_prompt: str, schema: type[T]) -> LLMResult[T]:
        """
        Raises LLMNotConfigured without an API key, and LLMRequestFailed when the call fails or times out,
        the model refuses, or its output does not fit the schema.
        """
        if not self.api_key:
            raise LLMNotConfigured
        # No retries: the user gets an error at once and decides whether to generate again
        with OpenAI(api_key=self.api_key, timeout=LLM_TIMEOUT_SECONDS, max_retries=0) as client:
            try:
                response = client.responses.parse(
                    model=LLM_MODEL,
                    instructions=system_prompt,
                    input=user_prompt,
                    text_format=schema,
                    temperature=LLM_TEMPERATURE,
                    reasoning={"effort": LLM_REASONING_EFFORT},
                    # OpenAI would otherwise keep the response, which is based on the CV, for 30 days
                    store=False
                )
            except (OpenAIError, ValidationError) as error:
                raise LLMRequestFailed from error
        # None when the model refused to answer
        if response.output_parsed is None:
            raise LLMRequestFailed
        return LLMResult(
            parsed=response.output_parsed,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens
        )
