from typing import Dict, List, Optional, Literal
from pydantic import BaseModel, Field


Status = Literal[
    "ok",
    "missing_in_aws",
    "missing_in_ado",
    "value_mismatch",
    "alias_mismatch",
    "reference_unresolved",
]


class DiffDetail(BaseModel):
    kind: Literal["first_diff", "length", "whitespace"] = "first_diff"
    index: Optional[int] = None

    # Valores completos (sin recortes)
    left_full: Optional[str] = None
    right_full: Optional[str] = None

    # Un puntero visual para ubicar la diferencia (no recorta el valor, solo te da el "mapa")
    pointer: Optional[str] = None

    note: Optional[str] = None
class ComparedItem(BaseModel):
    # La llave “final” que debería existir en AWS (ej: URL_APIPREPAGO)
    key: str

    # Valor final (escape-parsed) para CI/CD
    ado_value_ci: Optional[str] = None
    ado_value_cd: Optional[str] = None
    ado_value_effective: Optional[str] = None  # CD over CI

    # Valor en AWS
    aws_value: Optional[str] = None

    # Referencia detectada si venía de $(...)
    reference_token: Optional[str] = None  # ej: $(TOKEN_NOVASOFT_DESARROLLO)
    reference_resolved_value: Optional[str] = None  # valor desde credencialsbd/ci/cd si se pudo

    # Si detectamos que el token apunta a una llave distinta en AWS (alias)
    aws_alias_key: Optional[str] = None  # ej: URL_TOKEN_NOVASOFT

    status: Status
    diff: Optional[DiffDetail] = None


class CompareOnlyEscapeMeta(BaseModel):
    precedence: str = "CD_over_CI"
    strip_quotes: bool = True
    keep_whitespace: bool = True


class CompareOnlyEscapeLambdaResult(BaseModel):
    lambda_name: str
    variables_key_found_in_ci: Optional[str] = None
    variables_key_found_in_cd: Optional[str] = None
    items: List[ComparedItem] = Field(default_factory=list)

    counts: Dict[str, int] = Field(default_factory=dict)


class CompareOnlyEscapeResponse(BaseModel):
    meta: CompareOnlyEscapeMeta = CompareOnlyEscapeMeta()
    result: CompareOnlyEscapeLambdaResult
