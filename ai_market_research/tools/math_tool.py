from __future__ import annotations
import json, math, re
from typing import Any
from langchain.tools import BaseTool

_SAFE = {"__builtins__": {}, "math": math, "abs": abs, "round": round,
         "min": min, "max": max, "sum": sum, "pow": pow, "sqrt": math.sqrt}


class MathCalculatorTool(BaseTool):
    name: str = "math_calculator"
    description: str = (
        'Precise financial math. Input JSON: {"operation":"pct_change","old":100,"new":130} '
        '| {"operation":"cagr","start":50,"end":100,"years":5} '
        '| {"operation":"projection","base":200,"cagr_pct":12,"years":3} '
        '| {"operation":"eval","expr":"250*1.12**3"}'
    )

    def _run(self, input_str: str, **kwargs: Any) -> str:
        try:
            p = json.loads(input_str)
        except Exception:
            return f"Error: input must be JSON. Got: {input_str!r}"
        op = p.get("operation", "eval")
        try:
            if op == "pct_change":
                r = ((float(p["new"]) - float(p["old"])) / float(p["old"])) * 100
                return f"Percentage change: {r:+.2f}%"
            if op == "cagr":
                r = ((float(p["end"]) / float(p["start"])) ** (1 / float(p["years"])) - 1) * 100
                return f"CAGR: {r:.2f}%"
            if op == "projection":
                r = float(p["base"]) * ((1 + float(p["cagr_pct"]) / 100) ** int(p["years"]))
                return f"Projected value: {r:,.2f}"
            if op == "eval":
                expr = p["expr"]
                if re.search(r"(__|\bimport\b|\bexec\b|\beval\b|\bopen\b)", expr):
                    return "Error: forbidden expression"
                return f"Result: {float(eval(expr, _SAFE))}"  # noqa: S307
            return f"Unknown operation: {op}"
        except Exception as e:
            return f"Calculation error: {e}"

    async def _arun(self, input_str: str, **kwargs: Any) -> str:
        return self._run(input_str, **kwargs)
