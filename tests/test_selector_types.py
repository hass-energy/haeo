"""Tests for generating the selector bundle's TypeScript types."""

from typing import Literal, NotRequired, TypedDict

from tools.selector_types import OUTPUT, TypeScriptWriter, generate

type Kind = Literal["a", "b"]


class Child(TypedDict):
    """A nested config."""

    name: str


class Example(TypedDict):
    """An example config.

    Only the summary becomes the comment.
    """

    kind: Kind
    children: list[Child]
    limits: dict[str, float]
    flag: bool | None
    note: NotRequired[str]


def test_generated_types_match_the_python_selectors() -> None:
    """The bundle's generated types are what the selectors' Python types generate now."""
    assert OUTPUT.read_text(encoding="utf-8") == generate(), "Run `uv run python -m tools.selector_types`"


def test_typed_dicts_become_interfaces_and_aliases_named_types() -> None:
    """A TypedDict becomes an interface with its summary, an alias a named type, and optional keys optional."""
    writer = TypeScriptWriter()

    assert writer.type(Example) == "Example"
    assert writer.named == {
        "Example": (
            "/** An example config. */\n"
            "export interface Example {\n"
            "  kind: Kind;\n"
            "  children: Child[];\n"
            "  limits: Record<string, number>;\n"
            "  flag: boolean | null;\n"
            "  note?: string;\n"
            "}\n"
        ),
        "Kind": 'export type Kind = "a" | "b";\n',
        "Child": "/** A nested config. */\nexport interface Child {\n  name: string;\n}\n",
    }
