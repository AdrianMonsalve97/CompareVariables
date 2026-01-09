import re
from typing import Dict, Tuple, Optional, List


_ENV_LINE_RE = re.compile(r'^\s*([A-Za-z0-9_.-]+)\s*=\s*(.*)\s*$')


def parse_env_kv(text: str) -> Dict[str, str]:
    """
    Parser tolerante:
    - líneas tipo KEY=VALUE
    - conserva VALUE casi tal cual
    - ignora comentarios con # al inicio de línea
    """
    out: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            continue
        m = _ENV_LINE_RE.match(line)
        if not m:
            continue
        key = m.group(1).strip()
        val = m.group(2).strip()
        out[key] = val
    return out


def find_lambda_variables_key(env: Dict[str, str], lambda_name: str) -> Optional[str]:
    """
    Busca:
      variables_<lambda>
      variables-<lambda>
    """
    candidates = [
        f"variables_{lambda_name}",
        f"variables-{lambda_name}",
    ]
    for c in candidates:
        if c in env:
            return c
    # fallback: búsqueda case-insensitive por si viene raro
    low = {k.lower(): k for k in env.keys()}
    for c in candidates:
        if c.lower() in low:
            return low[c.lower()]
    return None


def unescape_ado_value(raw: str) -> str:
    """
    ADO suele traer:
      $(CONEXION...);\\\"KEY\\\"=\\\"VALUE\\\";...
    Queremos que quede:
      $(CONEXION...);"KEY"="VALUE";...
    """
    v = raw
    # quita comillas exteriores si vienen
    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
        v = v[1:-1]

    # ADO: \" viene como \\\" en el .env
    v = v.replace("\\\\\"", "\"")
    v = v.replace("\\\"", "\"")

    # normaliza escapes típicos
    v = v.replace("\\\\", "\\")
    return v


_PAIR_RE = re.compile(r'"([^"]+)"\s*=\s*"([^"]*)"\s*;?')
_TOKEN_RE = re.compile(r"\$\(([A-Za-z0-9_.-]+)\)")


def parse_escape_pairs(unescaped: str) -> Dict[str, str]:
    """
    Extrae pares "KEY"="VALUE" del string.
    Si hay cosas raras (como {''}) dentro del VALUE, se quedan literales mientras estén dentro de " ".
    """
    pairs: Dict[str, str] = {}
    for m in _PAIR_RE.finditer(unescaped):
        k = m.group(1)
        v = m.group(2)
        pairs[k] = v
    return pairs


def extract_reference_tokens(unescaped: str) -> List[str]:
    """
    Devuelve tokens completos: $(TOKEN_...)
    """
    return [f"$({m.group(1)})" for m in _TOKEN_RE.finditer(unescaped)]


def effective_value(ci_val: Optional[str], cd_val: Optional[str]) -> Optional[str]:
    # precedence: CD_over_CI
    return cd_val if cd_val is not None else ci_val
