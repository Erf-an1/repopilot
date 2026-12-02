import json
from unittest.mock import patch

from repopilot.providers.lm_studio import LMStudioProvider


def test_generate_sends_request_to_lm_studio():
    provider = LMStudioProvider()

    response_data = {
        "choices": [
            {
                "message": {
                    "content": "Generated code"
                }
            }
        ]
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return json.dumps(response_data).encode("utf-8")

    with patch(
        "repopilot.providers.lm_studio.urlopen",
        return_value=FakeResponse()
    ) as mock_urlopen:
        result = provider.generate("Write a Python function")

    assert result == "Generated code"
    mock_urlopen.assert_called_once()


def test_generate_sends_correct_prompt():
    provider = LMStudioProvider()

    response_data = {
        "choices": [
            {
                "message": {
                    "content": "Hello"
                }
            }
        ]
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self):
            return json.dumps(response_data).encode("utf-8")

    with patch(
        "repopilot.providers.lm_studio.urlopen",
        return_value=FakeResponse()
    ) as mock_urlopen:
        provider.generate("Explain Python")

    request = mock_urlopen.call_args.args[0]
    payload = json.loads(request.data.decode("utf-8"))

    assert payload["messages"][0]["content"] == "Explain Python"
    assert payload["model"] == "qwen2.5-coder-3b-instruct"