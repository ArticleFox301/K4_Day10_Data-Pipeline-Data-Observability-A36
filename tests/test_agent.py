from types import SimpleNamespace

from retrieval.agent import _flatten_content, run_agent_question


class _Agent:
    def __init__(self, content):
        self.content = content

    def invoke(self, payload):
        assert payload["messages"][0]["role"] == "user"
        return {"messages": [SimpleNamespace(content=self.content)]}


def test_run_agent_question_supports_text_content():
    assert run_agent_question(_Agent("answer"), "question") == "answer"


def test_run_agent_question_supports_block_content():
    content = [{"type": "text", "text": "first"}, {"type": "text", "text": "second"}]
    assert run_agent_question(_Agent(content), "question") == "first second"


def test_flatten_content_joins_provider_text_blocks():
    content = [{"type": "text", "text": "Hello"}, {"type": "text", "text": "world"}]

    assert _flatten_content(content) == "Hello world"


def test_flatten_content_keeps_plain_strings():
    assert _flatten_content("plain answer") == "plain answer"


def test_flatten_content_ignores_non_text_blocks():
    content = [
        {"type": "tool_use", "id": "1", "name": "lookup"},
        {"type": "text", "text": "answer"},
    ]

    assert _flatten_content(content) == "answer"
    assert _flatten_content([{"type": "tool_use", "id": "1"}]) == ""


def test_flatten_content_falls_back_to_string():
    assert _flatten_content(None) == "None"
    assert _flatten_content(42) == "42"
