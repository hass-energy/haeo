"""Tests for generating the selector bundle's TypeScript types."""

from pathlib import Path
import sys
from typing import Annotated, Literal, NotRequired, TypedDict

from homeassistant.helpers.selector import Selector
import pytest

from tools import selector_types
from tools.selector_types import OUTPUT, TypeScriptWriter, generate, translation_keys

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


class Undocumented(TypedDict):  # noqa: D101 (a TypedDict without a docstring is the case under test)
    count: Annotated[int, "a hint"]


def test_an_undocumented_typed_dict_has_no_comment_and_annotations_are_their_type() -> None:
    """A TypedDict without a docstring gets no comment, and an annotated type is the type it annotates."""
    writer = TypeScriptWriter()
    writer.type(Undocumented)

    assert writer.named == {"Undocumented": "export interface Undocumented {\n  count: number;\n}\n"}


def test_a_type_with_no_typescript_is_an_error() -> None:
    """A type the writer cannot translate fails rather than becoming something wrong."""
    with pytest.raises(TypeError):
        TypeScriptWriter().type(set[int])


def test_a_selector_without_strings_adds_no_keys() -> None:
    """Only selectors that list their strings add keys."""

    class Silent(Selector[dict[str, object]]):
        selector_type = "silent"

    assert translation_keys([Silent]) == (
        "/** Each selector string's key under the integration's selector translations, with its placeholders. */\n"
        "export interface SelectorStrings {\n}\n"
    )


def test_the_command_writes_the_types_and_checks_them(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The command writes the generated file, and --check fails until it is current."""
    output = tmp_path / "generated.ts"
    monkeypatch.setattr(selector_types, "OUTPUT", output)
    monkeypatch.setattr(selector_types, "PROJECT_ROOT", tmp_path)

    monkeypatch.setattr(sys, "argv", ["selector_types", "--check"])
    assert selector_types.main() == 1

    monkeypatch.setattr(sys, "argv", ["selector_types"])
    assert selector_types.main() == 0
    assert output.read_text(encoding="utf-8") == generate()

    monkeypatch.setattr(sys, "argv", ["selector_types", "--check"])
    assert selector_types.main() == 0
