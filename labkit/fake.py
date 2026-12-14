"""A scripted stand-in for the Anthropic client, so labs and tests run with no key and no cost.

It returns objects shaped like the SDK's: .content blocks with .type, .stop_reason and .usage.
Script it with a list of replies; each reply is a string (a text answer) or a list of
("tool", name, input_dict) tuples (tool calls).
"""
import itertools
from types import SimpleNamespace as NS


def _usage(n_in=100, n_out=50):
    return NS(input_tokens=n_in, output_tokens=n_out)


def make_reply(item):
    if isinstance(item, str):
        return NS(content=[NS(type="text", text=item)], stop_reason="end_turn", usage=_usage())
    blocks = []
    for i, (_, name, args) in enumerate(item):
        blocks.append(NS(type="tool_use", id=f"toolu_fake_{name}_{i}", name=name, input=args))
    return NS(content=blocks, stop_reason="tool_use", usage=_usage())


class FakeMessages:
    def __init__(self, script):
        self.script = iter(script)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append({**kwargs, "messages": list(kwargs.get("messages", []))})
        try:
            return make_reply(next(self.script))
        except StopIteration:
            return make_reply("FAKE: script ran out")


class FakeClient:
    def __init__(self, script):
        self.messages = FakeMessages(script)

    @classmethod
    def default(cls):
        return cls(itertools.repeat('{"note": "fake model reply"}'))
