from types import SimpleNamespace

from retrieval.agent import run_agent_question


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
    assert run_agent_question(_Agent(content), "question") == "first\nsecond"
