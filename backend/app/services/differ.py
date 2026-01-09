from typing import Optional
from app.models.models import DiffDetail


def _make_pointer(index: int, max_len: int) -> str:
    # pointer del mismo largo del string (o del mayor), con un ^ donde está el diff
    if index < 0:
        index = 0
    if index > max_len:
        index = max_len
    return (" " * index) + "^"


def first_diff(a: str, b: str) -> Optional[DiffDetail]:
    if a == b:
        return None

    min_len = min(len(a), len(b))
    for i in range(min_len):
        if a[i] != b[i]:
            return DiffDetail(
                kind="first_diff",
                index=i,
                left_full=a,
                right_full=b,
                pointer=_make_pointer(i, max(len(a), len(b))),
                note="Primer carácter diferente (comparación exacta, incluye espacios).",
            )

    # Si llegó aquí, uno es prefijo del otro
    if len(a) != len(b):
        return DiffDetail(
            kind="length",
            index=min_len,
            left_full=a,
            right_full=b,
            pointer=_make_pointer(min_len, max(len(a), len(b))),
            note="Longitud diferente (uno tiene caracteres extra al final).",
        )

    return DiffDetail(
        kind="first_diff",
        index=0,
        left_full=a,
        right_full=b,
        pointer="^",
        note="Diferencia detectada.",
    )


def whitespace_only(a: str, b: str) -> bool:
    return a != b and a.strip() == b.strip()
