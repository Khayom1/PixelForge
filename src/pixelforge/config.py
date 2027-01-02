"""Environment-based runtime configuration."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from ipaddress import IPv6Address, ip_address
from math import isfinite
from unicodedata import category
from urllib.parse import SplitResult, urlsplit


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


def valid_agent_steps(steps: object) -> bool:
    """Only an integer in the existing bounded step range is valid."""
    return type(steps) is int and 1 <= steps <= 32


def _valid_endpoint_authority(parsed: SplitResult) -> bool:
    """Check literal host and optional port before urllib can decode the authority.

    The HTTP request adapter unquotes the netloc. Encoded hostname delimiters
    could otherwise turn into a different or malformed request host after
    urlsplit validation. A properly encoded IPv6 scope separator is the only
    authority escape retained; encoded path bytes remain independent.
    """
    authority = parsed.netloc
    if authority.startswith("["):
        closing = authority.find("]")
        if closing < 2:
            return False
        literal, suffix = authority[1:closing], authority[closing + 1:]
        if suffix and (not suffix.startswith(":") or not re.fullmatch(r"[0-9]+", suffix[1:])):
            return False
        # The URI spelling of an IPv6 zone separator is %25. Permit a
        # nonempty unreserved zone identifier, not additional encoded
        # delimiters/controls or an empty decoded zone.
        if "%" in literal:
            address, separator, zone = literal.partition("%25")
            if not separator or "%" in address or not re.fullmatch(r"[A-Za-z0-9_.~-]+", zone):
                return False
        else:
            address = literal
        try:
            IPv6Address(address)
        except ValueError:
            return False
        return True

    # Unbracketed hosts must not contain bracketed literals or more than
    # one colon. An explicitly supplied port must contain ASCII digits;
    # the existing parsed.port validation handles its numeric bounds.
    if "[" in authority or "]" in authority:
        return False
    if ":" in authority:
        host, port = authority.rsplit(":", 1)
        if ":" in host or not re.fullmatch(r"[0-9]+", port):
            return False
    else:
        host = authority
    if not host or "%" in host or any(category(char) == "Cf" for char in host):
        return False
    # Test the same standard-library IDNA encoding used by HTTP hostname
    # transport without changing the user's configured URL. DNS-style
    # hostnames, IDNs, IP literals and local underscore aliases remain valid;
    # authority separators and invisible format characters do not.
    try:
        ascii_host = host.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", ascii_host):
        return False
    labels = ascii_host.removesuffix(".")
    return bool(labels and len(labels) <= 253
                and all(label and len(label) <= 63 for label in labels.split(".")))


def model_endpoint_error(base_url: object) -> str | None:
    """Return fixed endpoint guidance before configuration or provider transport."""
    try:
        if not isinstance(base_url, str):
            raise TypeError("Endpoint must be text")
        parsed = urlsplit(base_url)
        # Accessing port also rejects non-numeric and out-of-range values.
        port = parsed.port
        valid_url = (
            parsed.scheme in {"http", "https"}
            # urlsplit silently strips some raw controls and an empty
            # query or fragment; those delimiters break appended API paths.
            and not any(c.isspace() or category(c) in {"Cc", "Cs"} for c in base_url)
            # A literal Windows path separator is not a URI separator.
            # Do not accept it as an apparently valid model endpoint.
            and "\\" not in base_url
            and "?" not in base_url
            and "#" not in base_url
            and bool(parsed.hostname)
            and (port is None or 1 <= port <= 65535)
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
            and _valid_endpoint_authority(parsed)
        )
    except (ValueError, TypeError):
        valid_url = False
    if isinstance(base_url, str) and "\\" in base_url:
        return "PIXELFORGE_BASE_URL must use forward slashes (/) for URL separators, not raw backslashes."
    elif not valid_url:
        return (
            "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials, "
            "raw whitespace, control characters, query or fragment."
        )
    elif not parsed.path.isascii():
        # http.client serializes the request target as ASCII. Do not
        # rewrite the user's configured path or start a provider request.
        return "PIXELFORGE_BASE_URL path must use ASCII or percent-encoded UTF-8."
    elif re.search(r"%(?![0-9A-Fa-f]{2})", parsed.path):
        # Validate URI syntax only; preserve valid encoded bytes verbatim.
        return "PIXELFORGE_BASE_URL path must contain valid percent escapes (%HH)."
    elif re.search(r"[^A-Za-z0-9._~!$&'()*+,;=:@/%-]", parsed.path):
        # RFC 3986 section 3.3: a path allows URI segment characters,
        # slash separators and valid percent escapes. ASCII alone is
        # insufficient; do not guess or silently rewrite the endpoint.
        return "PIXELFORGE_BASE_URL path contains characters that must be percent-encoded."
    return None


MAX_API_KEY_LENGTH = 8192


def api_key_error(api_key: object) -> str | None:
    """Validate the shape of an opaque bearer credential, not its authenticity."""
    # An omitted or explicitly empty key preserves anonymous/local use.
    if api_key is None or (type(api_key) is str and api_key == ""):
        return None
    if (type(api_key) is not str or len(api_key) > MAX_API_KEY_LENGTH
            or any(not 33 <= ord(char) <= 126 for char in api_key)):
        return (
            "PIXELFORGE_API_KEY must be a visible ASCII token without whitespace or "
            f"control characters, at most {MAX_API_KEY_LENGTH} characters."
        )
    return None


def _is_loopback_host(host: str | None) -> bool:
    if not host:
        return False
    if host.rstrip(".").lower() == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def is_loopback_endpoint(base_url: str) -> bool:
    """Use the existing lexical loopback policy on an already validated endpoint."""
    return _is_loopback_host(urlsplit(base_url).hostname)


def credential_transport_error(base_url: str, api_key: str | None) -> str | None:
    """Apply the existing HTTPS/loopback rule to an already validated endpoint/key."""
    if not api_key:
        return None
    parsed = urlsplit(base_url)
    if parsed.scheme != "https" and not _is_loopback_host(parsed.hostname):
        return "API keys require HTTPS; plain HTTP is allowed only for loopback providers."
    return None


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str = field(default="https://api.openai.com/v1", repr=False)
    model: str = ""
    api_key: str | None = field(default=None, repr=False)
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

    def _model_setting_errors(
        self, *, require_model: bool = True, check_credentials: bool = True,
    ) -> Iterator[tuple[str, str]]:
        if self.model == "" and not require_model:
            pass  # The existing diagnostic skips its chat probe without a model.
        else:
            model_error = model_name_error(self.model)
            if model_error is not None:
                yield "PIXELFORGE_MODEL", model_error
        endpoint_error = model_endpoint_error(self.base_url)
        if endpoint_error is not None:
            yield "PIXELFORGE_BASE_URL", endpoint_error
        if check_credentials:
            key_error = api_key_error(self.api_key)
            if key_error is not None:
                yield "PIXELFORGE_API_KEY", key_error
            elif endpoint_error is None:
                transport_error = credential_transport_error(self.base_url, self.api_key)
                if transport_error is not None:
                    yield "PIXELFORGE_API_KEY", transport_error
        # Direct callers do not pass through the environment string parser.
        # Reject booleans, non-numeric types and fractional step counts.
        # Check the range before isfinite to avoid overflowing a huge integer.
        timeout_error = model_timeout_error(self.timeout_seconds)
        if timeout_error is not None:
            yield "PIXELFORGE_TIMEOUT", timeout_error
        if not valid_agent_steps(self.max_agent_steps):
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
    # The offline command deliberately does not read or validate credentials.
    errors = dict(settings._model_setting_errors(check_credentials=False))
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
