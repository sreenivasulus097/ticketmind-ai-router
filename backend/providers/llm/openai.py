import logging
import os
from providers.llm.base import BaseLLMProvider, LLMResponse
from config.settings import settings

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """Real OpenAI LLM provider using GPT-4 or GPT-3.5-turbo"""

    def __init__(self):
        try:
            import openai
            from openai import OpenAI

            # Initialize OpenAI client
            api_key = settings.openai_api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OpenAI API key not configured in settings or OPENAI_API_KEY env var")

            self.client = OpenAI(api_key=api_key)
            self.model = settings.openai_model or "gpt-4"
            self.temperature = 0.1  # Low temperature for consistent analysis
            self.max_tokens = 2000

            logger.info(f"OpenAI provider initialized with model: {self.model}")

        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI provider: {e}")
            raise

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 1000
    ) -> LLMResponse:
        """Call OpenAI API with system and user prompts"""
        try:
            # Use sync client in async context (OpenAI handles this internally)
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
            )

            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens

            # Calculate cost based on model
            cost_usd = self._calculate_cost(tokens_used)

            logger.info(
                f"OpenAI API call: model={self.model}, tokens={tokens_used}, "
                f"cost=${cost_usd:.6f}"
            )

            return LLMResponse(
                content=content,
                tokens_used=tokens_used,
                cost_usd=cost_usd,
                model=self.model
            )

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise

    def _calculate_cost(self, tokens: int) -> float:
        """Calculate cost based on model and token count"""
        # Pricing as of 2024 (update as needed)
        if "gpt-4" in self.model:
            # GPT-4: $0.03 per 1K input, $0.06 per 1K output
            # Assuming 1:1 ratio input:output
            input_cost = (tokens / 2) * 0.03 / 1000
            output_cost = (tokens / 2) * 0.06 / 1000
            return input_cost + output_cost
        elif "gpt-3.5" in self.model:
            # GPT-3.5-turbo: $0.0005 per 1K input, $0.0015 per 1K output
            input_cost = (tokens / 2) * 0.0005 / 1000
            output_cost = (tokens / 2) * 0.0015 / 1000
            return input_cost + output_cost
        else:
            # Default pricing
            return (tokens * 0.001) / 1000

    def get_model_name(self) -> str:
        return self.model
