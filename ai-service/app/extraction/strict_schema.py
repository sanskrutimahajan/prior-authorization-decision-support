"""JSON schema to send in strict structured-output mode.

Strict mode rejects some JSON Schema keywords (for numbers: minimum, maximum, multipleOf; for
strings: minLength, maxLength, pattern, format; for arrays: minItems, maxItems, uniqueItems):
https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs
They are removed from what the model sees. They are not lost: every answer is validated against
the full Pydantic model afterwards.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

UNSUPPORTED = frozenset(
    {
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "multipleOf",
        "minLength",
        "maxLength",
        "pattern",
        "format",
        "minItems",
        "maxItems",
        "uniqueItems",
        "contains",
        "minContains",
        "maxContains",
        "patternProperties",
        "unevaluatedProperties",
        "unevaluatedItems",
        "propertyNames",
        "minProperties",
        "maxProperties",
    }
)


def _strip(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _strip(v) for k, v in node.items() if k not in UNSUPPORTED}
    if isinstance(node, list):
        return [_strip(v) for v in node]
    return node


def strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    stripped: dict[str, Any] = _strip(model.model_json_schema())
    return stripped
