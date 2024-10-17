"""Tests for PromptTemplate and @prompt decorator."""

from evalkit.prompt import PromptTemplate, prompt, get_prompt, list_prompts


class TestPromptTemplate:
    def test_basic_creation(self):
        pt = PromptTemplate("Hello {name}!", name="greet", version="1.0")
        assert pt.name == "greet"
        assert pt.version == "1.0"
        assert pt.variables == ["name"]

    def test_render(self):
        pt = PromptTemplate("Hello {name}, you are {age}!", name="greet")
        result = pt.render(name="Alice", age="30")
        assert result == "Hello Alice, you are 30!"

    def test_render_missing_variable(self):
        pt = PromptTemplate("Hello {name}!", name="greet")
        try:
            pt.render()
            assert False, "Should have raised ValueError"
        except ValueError as exc:
            assert "name" in str(exc)

    def test_variables_extracted(self):
        pt = PromptTemplate("Translate {text} from {source} to {target}")
        assert set(pt.variables) == {"text", "source", "target"}

    def test_content_hash(self):
        pt = PromptTemplate("Hello {name}!")
        hash1 = pt.content_hash
        assert isinstance(hash1, str)
        assert len(hash1) == 16

        # Same content should produce same hash
        pt2 = PromptTemplate("Hello {name}!")
        assert pt.content_hash == pt2.content_hash

        # Different content should produce different hash
        pt3 = PromptTemplate("Goodbye {name}!")
        assert pt.content_hash != pt3.content_hash

    def test_version_history(self):
        pt = PromptTemplate("v1: {x}", name="test", version="1.0")
        assert len(pt.history) == 1
        assert pt.history[0].version == "1.0"

        pt.update("v2: {x}", version="2.0")
        assert len(pt.history) == 2
        assert pt.version == "2.0"
        assert pt.history[1].version == "2.0"

    def test_update_no_change(self):
        pt = PromptTemplate("Hello {name}!", version="1.0")
        pt.update("Hello {name}!")  # Same content
        assert len(pt.history) == 1
        assert pt.version == "1.0"

    def test_auto_version_bump(self):
        pt = PromptTemplate("v1: {x}", version="1.0")
        pt.update("v2: {x}")  # No version specified, should auto-increment
        assert pt.version == "1.1"

    def test_has_changed_since(self):
        pt = PromptTemplate("v1: {x}", version="1.0")
        assert not pt.has_changed_since("1.0")
        pt.update("v2: {x}", version="2.0")
        assert pt.has_changed_since("1.0")

    def test_duplicate_variables_deduplicated(self):
        pt = PromptTemplate("{x} and {x} and {y}")
        assert pt.variables == ["x", "y"]

    def test_repr(self):
        pt = PromptTemplate("Hello {name}!", name="greet", version="1.0")
        r = repr(pt)
        assert "greet" in r
        assert "1.0" in r


class TestPromptDecorator:
    def test_basic_decorator(self):
        @prompt(name="test_dec", version="1.0")
        def my_prompt(text: str) -> str:
            return f"Process: {text}"

        result = my_prompt(text="hello")
        assert result == "Process: hello"

    def test_template_attached(self):
        @prompt(name="test_attached", version="2.0")
        def my_prompt(text: str) -> str:
            return f"Do: {text}"

        assert hasattr(my_prompt, "template")
        assert my_prompt.template.name == "test_attached"
        assert my_prompt.template.version == "2.0"

    def test_decorator_registers_prompt(self):
        @prompt(name="registered_test", version="1.0")
        def my_prompt(x: str) -> str:
            return f"Test: {x}"

        found = get_prompt("registered_test")
        assert found is not None
        assert found.name == "registered_test"

    def test_multi_variable_prompt(self):
        @prompt(name="multi_var", version="1.0")
        def translate(text: str, target_lang: str) -> str:
            return f"Translate to {target_lang}: {text}"

        result = translate(text="hello", target_lang="French")
        assert result == "Translate to French: hello"
        assert set(translate.template.variables) == {"text", "target_lang"}
