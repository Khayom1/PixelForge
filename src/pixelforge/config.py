"""Environment-based runtime configuration."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from math import isfinite
from unicodedata import category
from urllib.parse import urlsplit


def model_name_error(model: object) -> str | None:
    """Return fixed validation guidance shared by setup and model discovery."""
    if not isinstance(model, str) or not model.strip() or len(model) > 200:
        return "PIXELFORGE_MODEL is required and must be at most 200 characters."
    if model != model.strip() or any(category(c) in {"Cc", "Cs"} for c in model):
        return "PIXELFORGE_MODEL must not contain leading or trailing whitespace or invalid control text."
    return None


def model_timeout_error(timeout: object) -> str | None:
    """Use the same bounded timeout for CLI setup and direct provider calls."""
    # Check type and range before isfinite to avoid overflowing huge integers.
    if (type(timeout) not in (int, float)
            or not 1 <= timeout <= 600
            or not isfinite(timeout)):
        return "PIXELFORGE_TIMEOUT must be between 1 and 600 seconds."
    return None


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str = "https://api.openai.com/v1"
    model: str = ""
    api_key: str | None = None
    timeout_seconds: float = 60.0
    max_agent_steps: int = 8

    @classmethod
    def from_env(cls) -> Settings:
        try:
            timeout = float(os.getenv("PIXELFORGE_TIMEOUT", "60"))
        except ValueError:
            raise ValueError("PIXELFORGE_TIMEOUT must be a number between 1 and 600 seconds.") from None
        try:
            steps = int(os.getenv("PIXELFORGE_MAX_STEPS", "8"))
        except ValueError:
            raise ValueError("PIXELFORGE_MAX_STEPS must be an integer.") from None
        return cls(
            base_url=os.getenv("PIXELFORGE_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            model=os.getenv("PIXELFORGE_MODEL", ""),
            api_key=os.getenv("PIXELFORGE_API_KEY") or None,
            timeout_seconds=timeout,
            max_agent_steps=max(1, min(steps, 32)),
        )

    def validate_for_model_use(self) -> None:
        error = next(self._model_setting_errors(), None)
        if error is not None:
            raise ValueError(error[1])

    def validate_for_capability_discovery(self) -> None:
        """Apply local endpoint limits; an empty model still permits model listing."""
        error = next(self._model_setting_errors(require_model=False), None)
        if error is not None:
            raise ValueError(error[1])

    def _model_setting_errors(self, *, require_model: bool = True) -> Iterator[tuple[str, str]]:
        if self.model == "" and not require_model:
            pass  # The existing diagnostic skips its chat probe without a model.
        else:
            model_error = model_name_error(self.model)
            if model_error is not None:
                yield "PIXELFORGE_MODEL", model_error
        try:
            if not isinstance(self.base_url, str):
                raise TypeError("Endpoint must be text")
            parsed = urlsplit(self.base_url)
            # Accessing port also rejects non-numeric and out-of-range values.
            port = parsed.port
            valid_url = (
                parsed.scheme in {"http", "https"}
                # urlsplit silently strips some raw controls and an empty
                # query or fragment; those delimiters break appended API paths.
                and not any(c.isspace() or category(c) in {"Cc", "Cs"} for c in self.base_url)
                # A literal Windows path separator is not a URI separator.
                # Do not accept it as an apparently valid model endpoint.
                and "\\" not in self.base_url
                and "?" not in self.base_url
                and "#" not in self.base_url
                and bool(parsed.hostname)
                and (port is None or 1 <= port <= 65535)
                and parsed.username is None
                and parsed.password is None
                and not parsed.query
                and not parsed.fragment
            )
        except (ValueError, TypeError):
            valid_url = False
        if isinstance(self.base_url, str) and "\\" in self.base_url:
            yield (
                "PIXELFORGE_BASE_URL",
                "PIXELFORGE_BASE_URL must use forward slashes (/) for URL separators, not raw backslashes.",
            )
        elif not valid_url:
            yield (
                "PIXELFORGE_BASE_URL",
                (
                    "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials, "
                    "raw whitespace, control characters, query or fragment."
                ),
            )
        elif not parsed.path.isascii():
            # http.client serializes the request target as ASCII. Do not
            # rewrite the user's configured path or start a provider request.
            yield (
                "PIXELFORGE_BASE_URL",
                "PIXELFORGE_BASE_URL path must use ASCII or percent-encoded UTF-8.",
            )
        elif re.search(r"%(?![0-9A-Fa-f]{2})", parsed.path):
            # Validate URI syntax only; preserve valid encoded bytes verbatim.
            yield (
                "PIXELFORGE_BASE_URL",
                "PIXELFORGE_BASE_URL path must contain valid percent escapes (%HH).",
            )
        elif re.search(r"[^A-Za-z0-9._~!$&'()*+,;=:@/%-]", parsed.path):
            # RFC 3986 section 3.3: a path allows URI segment characters,
            # slash separators and valid percent escapes. ASCII alone is
            # insufficient; do not guess or silently rewrite the endpoint.
            yield (
                "PIXELFORGE_BASE_URL",
                "PIXELFORGE_BASE_URL path contains characters that must be percent-encoded.",
            )
        # Direct callers do not pass through the environment string parser.
        # Reject booleans, non-numeric types and fractional step counts.
        # Check the range before isfinite to avoid overflowing a huge integer.
        timeout_error = model_timeout_error(self.timeout_seconds)
        if timeout_error is not None:
            yield "PIXELFORGE_TIMEOUT", timeout_error
        if type(self.max_agent_steps) is not int or not 1 <= self.max_agent_steps <= 32:
            yield "PIXELFORGE_MAX_STEPS", "PIXELFORGE_MAX_STEPS must be between 1 and 32."


def check_model_setup() -> dict[str, object]:
    """Check the environment's model settings without reading a key or contacting a provider."""
    defaults = Settings()
    base_url = os.getenv("PIXELFORGE_BASE_URL")
    model = os.getenv("PIXELFORGE_MODEL", defaults.model)
    try:
        timeout = float(os.getenv("PIXELFORGE_TIMEOUT", str(defaults.timeout_seconds)))
    except ValueError:
        timeout = float("nan")

    try:
        configured_steps = int(os.getenv("PIXELFORGE_MAX_STEPS", str(defaults.max_agent_steps)))
    except ValueError:
        configured_steps = None

    steps = max(1, min(configured_steps, 32)) if configured_steps is not None else 0
    settings = Settings(
        base_url=(defaults.base_url if base_url is None else base_url).rstrip("/"),
        model=model,
        timeout_seconds=timeout,
        max_agent_steps=steps,
    )
    errors = dict(settings._model_setting_errors())
    if configured_steps is None:
        errors["PIXELFORGE_MAX_STEPS"] = "PIXELFORGE_MAX_STEPS must be an integer."

    valid_messages = {
        "PIXELFORGE_MODEL": "A model name is configured.",
        "PIXELFORGE_BASE_URL": (
            "Using the default hosted endpoint. For a local server, set PIXELFORGE_BASE_URL."
            if base_url is None else "The configured endpoint has the expected HTTP(S) format."
        ),
        "PIXELFORGE_TIMEOUT": "The timeout is between 1 and 600 seconds.",
        "PIXELFORGE_MAX_STEPS": (
            f"PixelForge will use {steps} agent steps (the supported range is 1–32)."
        ),
    }
    return {
        "ok": not errors,
        "checks": [
            {"setting": setting, "ok": setting not in errors, "detail": errors.get(setting, detail)}
            for setting, detail in valid_messages.items()
        ],
        "note": "The provider was not contacted; credentials and model availability were not checked.",
    }
