import asyncio
import unittest
from unittest.mock import patch

from routers.chat import _is_greeting
from services.llm import LLMUnavailableError, stream_completion


class ChatBehaviorTests(unittest.TestCase):
    def test_greeting_only_messages_are_recognized(self) -> None:
        self.assertTrue(_is_greeting("Hi!"))
        self.assertTrue(_is_greeting("good morning"))
        self.assertFalse(_is_greeting("Hi, where is the deployment guide?"))

    def test_model_failure_raises_without_returning_retrieved_context(self) -> None:
        async def collect_response() -> str:
            return "".join(
                [token async for token in stream_completion([
                    {"role": "user", "content": "Question: hi\nKnowledge Base Context:\nprivate document excerpt"}
                ])]
            )

        with patch("services.llm._get_groq_client", side_effect=RuntimeError("invalid API key")):
            with self.assertRaises(LLMUnavailableError) as error:
                asyncio.run(collect_response())

        self.assertNotIn("private document excerpt", str(error.exception))


if __name__ == "__main__":
    unittest.main()
