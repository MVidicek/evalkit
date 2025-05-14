"""Prompt decorator and PromptTemplate class for version-tracked prompt management."""

from __future__ import annotations

import hashlib
import inspect
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable


@dataclass
class PromptVersion:
    """A single version snapshot of a prompt template."""

    version: str
    template: str
    content_hash: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class PromptTemplate:
    """A version-tracked prompt template with variable interpolation.

    Stores the template string, tracks variables, and maintains a version history.
    Templates use Python-style `{variable}` placeholders.
    """

    def __init__(
        self,
        template: str,
        name: str = "unnamed",
        version: str = "1.0",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.name = name
        self.template = template
        self.version = version
        self.metadata = metadata or {}
        self._variables: list[str] = self._extract_variables(template)
        self._history: list[PromptVersion] = []
        self._record_version(version, template)

    @staticmethod
    def _extract_variables(template: str) -> list[str]:
        """Extract {variable} placeholders from the template string."""
        return list(dict.fromkeys(re.findall(r"\{(\w+)\}", template)))

    @staticmethod
    def _hash_content(content: str) -> str:
        """Compute a SHA-256 hash of the template content."""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

    def _record_version(self, version: str, template: str) -> None:
        """Add a version entry to the history."""
        self._history.append(
            PromptVersion(
                version=version,
                template=template,
                content_hash=self._hash_content(template),
            )
        )

    @property
    def variables(self) -> list[str]:
        """List of variable names found in the template."""
        return list(self._variables)

    @property
    def content_hash(self) -> str:
        """SHA-256 hash (truncated) of the current template."""
        return self._hash_content(self.template)

    @property
    def history(self) -> list[PromptVersion]:
        """All recorded versions of this prompt."""
        return list(self._history)

    def render(self, **kwargs: Any) -> str:
        """Interpolate variables into the template string.

        Args:
            **kwargs: Variable values to substitute.

        Returns:
            The rendered prompt string.

        Raises:
            ValueError: If required variables are missing.
        """
        missing = set(self._variables) - set(kwargs.keys())
        if missing:
            raise ValueError(
                f"Missing required variables for prompt '{self.name}': {missing}"
            )
        return self.template.format(**kwargs)

    def update(self, template: str, version: str | None = None) -> None:
        """Update the template content and optionally bump the version.

        If the content hasn't changed, this is a no-op.
        """
        new_hash = self._hash_content(template)
        if new_hash == self.content_hash:
            return

        self.template = template
        self._variables = self._extract_variables(template)
        if version is not None:
            self.version = version
        else:
            # Auto-increment patch version
            parts = self.version.split(".")
            try:
                parts[-1] = str(int(parts[-1]) + 1)
            except ValueError:
                parts.append("1")
            self.version = ".".join(parts)

        self._record_version(self.version, template)

    def has_changed_since(self, version: str) -> bool:
        """Check whether the template has changed since a given version."""
        for entry in self._history:
            if entry.version == version:
                return entry.content_hash != self.content_hash
        return True

    def __repr__(self) -> str:
        return f"PromptTemplate(name={self.name!r}, version={self.version!r}, vars={self._variables})"


# Global registry of decorated prompts
_prompt_registry: dict[str, PromptTemplate] = {}


def prompt(
    name: str | None = None,
    version: str = "1.0",
    metadata: dict[str, Any] | None = None,
) -> Callable:
    """Decorator that wraps a function as a tracked PromptTemplate.

    The decorated function should accept keyword arguments matching the template
    variables and return a rendered prompt string.

    Usage::

        @prompt(name="classify", version="1.0")
        def classify_sentiment(text: str) -> str:
            return f"Classify sentiment as positive/negative/neutral: {text}"

        # Use as a function — returns the rendered string
        rendered = classify_sentiment(text="I love this!")
        rendered = classify_sentiment("I love this!")  # positional args also work

        # Access the PromptTemplate object
        classify_sentiment.template  # PromptTemplate instance
    """

    def decorator(func: Callable) -> Callable:
        prompt_name = name or func.__name__
        sig = inspect.signature(func)

        # Call the function once with placeholder values to capture the template pattern
        placeholders = {
            param_name: "{" + param_name + "}"
            for param_name in sig.parameters
        }
        template_str = func(**placeholders)

        pt = PromptTemplate(
            template=template_str,
            name=prompt_name,
            version=version,
            metadata=metadata or {},
        )
        _prompt_registry[prompt_name] = pt

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> str:
            # Bind positional args to parameter names
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            return pt.render(**bound.arguments)

        # Attach the PromptTemplate object for direct access
        wrapper.template = pt  # type: ignore[attr-defined]
        wrapper.prompt_template = pt  # type: ignore[attr-defined]
        return wrapper

    return decorator


def get_prompt(name: str) -> PromptTemplate | None:
    """Retrieve a registered prompt template by name."""
    return _prompt_registry.get(name)


def list_prompts() -> list[str]:
    """Return the names of all registered prompt templates."""
    return list(_prompt_registry.keys())
