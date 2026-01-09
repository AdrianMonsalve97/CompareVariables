from typing import Dict, Optional, List, Tuple
from app.models.models import (
    CompareOnlyEscapeResponse,
    CompareOnlyEscapeLambdaResult,
    ComparedItem,
)
from app.services.parsers import (
    parse_env_kv,
    find_lambda_variables_key,
    unescape_ado_value,
    parse_escape_pairs,
    extract_reference_tokens,
    effective_value,
)
from app.services.differ import first_diff, whitespace_only


def _strip_outer_quotes(v: str) -> str:
    vv = v.strip()
    if (vv.startswith('"') and vv.endswith('"')) or (vv.startswith("'") and vv.endswith("'")):
        return vv[1:-1]
    return vv


def _resolve_token_value(token: str, ci_env: Dict[str, str], cd_env: Dict[str, str], cred_env: Dict[str, str]) -> Optional[str]:
    """
    token llega como $(NAME). Buscamos NAME en:
      - credencialsbd
      - cd
      - ci
    """
    name = token.strip()[2:-1]  # $(NAME) -> NAME
    if name in cred_env:
        return _strip_outer_quotes(cred_env[name])
    if name in cd_env:
        return _strip_outer_quotes(cd_env[name])
    if name in ci_env:
        return _strip_outer_quotes(ci_env[name])
    return None


def _build_value_to_aws_key_index(aws_env: Dict[str, str]) -> Dict[str, str]:
    """
    Mapa: valor -> key en AWS (para detectar alias por valor igual).
    Ojo: si hay valores duplicados, el último gana (suficiente para tu caso típico).
    """
    idx: Dict[str, str] = {}
    for k, v in aws_env.items():
        idx[_strip_outer_quotes(v)] = k
    return idx


class EnvCompareService:
    def compare_only_escape(
        self,
        lambda_name: str,
        ci_text: str,
        cd_text: str,
        aws_text: str,
        credencialsbd_text: str = "",
    ) -> CompareOnlyEscapeResponse:
        ci_env = parse_env_kv(ci_text)
        cd_env = parse_env_kv(cd_text)
        aws_env = parse_env_kv(aws_text)
        cred_env = parse_env_kv(credencialsbd_text) if credencialsbd_text else {}

        ci_vars_key = find_lambda_variables_key(ci_env, lambda_name)
        cd_vars_key = find_lambda_variables_key(cd_env, lambda_name)

        ci_raw = ci_env.get(ci_vars_key) if ci_vars_key else None
        cd_raw = cd_env.get(cd_vars_key) if cd_vars_key else None

        ci_unescaped = unescape_ado_value(ci_raw) if ci_raw else ""
        cd_unescaped = unescape_ado_value(cd_raw) if cd_raw else ""

        # Pares finales por cada uno
        ci_pairs = parse_escape_pairs(ci_unescaped)
        cd_pairs = parse_escape_pairs(cd_unescaped)

        # precedence: CD over CI
        eff_pairs: Dict[str, str] = dict(ci_pairs)
        eff_pairs.update(cd_pairs)

        # tokens $(...) detectados (por si quieres mostrarlos)
        eff_unescaped = cd_unescaped if cd_unescaped else ci_unescaped
        tokens = extract_reference_tokens(eff_unescaped)

        # Índice valor->aws_key para detectar alias (token vs llave AWS)
        aws_value_index = _build_value_to_aws_key_index(aws_env)

        items: List[ComparedItem] = []

        # 1) comparar todas las llaves que salen del escape contra AWS
        for key, ado_val in eff_pairs.items():
            aws_val_raw = aws_env.get(key)
            aws_val = _strip_outer_quotes(aws_val_raw) if aws_val_raw is not None else None

            ci_v = ci_pairs.get(key)
            cd_v = cd_pairs.get(key)

            if aws_val is None:
                # no existe la llave con el mismo nombre en AWS
                # intentamos detectar si existe como "alias" por valor
                alias_key = aws_value_index.get(ado_val)
                if alias_key and alias_key != key:
                    items.append(
                        ComparedItem(
                            key=key,
                            ado_value_ci=ci_v,
                            ado_value_cd=cd_v,
                            ado_value_effective=ado_val,
                            aws_value=_strip_outer_quotes(aws_env.get(alias_key, "")),
                            aws_alias_key=alias_key,
                            status="alias_mismatch",
                            diff=None,
                        )
                    )
                else:
                    items.append(
                        ComparedItem(
                            key=key,
                            ado_value_ci=ci_v,
                            ado_value_cd=cd_v,
                            ado_value_effective=ado_val,
                            aws_value=None,
                            status="missing_in_aws",
                            diff=None,
                        )
                    )
                continue

            # Existe key en AWS: comparar valor EXACTO (incluye espacios)
            if aws_val == ado_val:
                items.append(
                    ComparedItem(
                        key=key,
                        ado_value_ci=ci_v,
                        ado_value_cd=cd_v,
                        ado_value_effective=ado_val,
                        aws_value=aws_val,
                        status="ok",
                        diff=None,
                    )
                )
            else:
                d = first_diff(ado_val, aws_val)
                if whitespace_only(ado_val, aws_val):
                    if d:
                        d.kind = "whitespace"
                        d.note = "Difieren solo por espacios al inicio/fin (pero se marca como mismatch porque pediste exactitud)."
                items.append(
                    ComparedItem(
                        key=key,
                        ado_value_ci=ci_v,
                        ado_value_cd=cd_v,
                        ado_value_effective=ado_val,
                        aws_value=aws_val,
                        status="value_mismatch",
                        diff=d,
                    )
                )

        # 2) detectar llaves en AWS que no están en ADO escape (solo del bloque variables_<lambda>)
        eff_keys = set(eff_pairs.keys())
        for aws_key, aws_val_raw in aws_env.items():
            # solo marcamos missing_in_ado si AWS key *parece* pertenecer al set relevante (heurística):
            # si el aws_key aparece en el string de escape o si está muy relacionado (aquí no hay 100% seguro).
            # Para tu necesidad, lo útil es: "AWS tiene variables que no están declaradas en el escape".
            if aws_key not in eff_keys:
                # evita meter ruido con cosas que claramente no son del bloque (si el usuario pasa un aws env solo de la lambda, esto está ok)
                items.append(
                    ComparedItem(
                        key=aws_key,
                        ado_value_ci=None,
                        ado_value_cd=None,
                        ado_value_effective=None,
                        aws_value=_strip_outer_quotes(aws_val_raw),
                        status="missing_in_ado",
                        diff=None,
                    )
                )

        # 3) tokens: si un token existe en CD/CI pero en AWS está como otra llave (URL_TOKEN_...), lo marcamos
        # Esto te ayuda con el caso: $(TOKEN_NOVASOFT_DESARROLLO) vs URL_TOKEN_NOVASOFT
        # 3) tokens: validar referencia (nombre) y valor contra AWS
        for token in tokens:
            token_name = token[2:-1]  # $(NAME) -> NAME
            resolved = _resolve_token_value(token, ci_env, cd_env, cred_env)

            if resolved is None:
                items.append(
                    ComparedItem(
                        key=token_name,
                        reference_token=token,
                        reference_resolved_value=None,
                        aws_value=None,
                        aws_alias_key=None,
                        status="reference_unresolved",
                    )
                )
                continue

            # Buscar si AWS tiene exactamente la misma llave que el token_name
            aws_same_key_raw = aws_env.get(token_name)
            aws_same_key_val = _strip_outer_quotes(aws_same_key_raw) if aws_same_key_raw is not None else None

            # Buscar alias por valor (dónde existe ese valor en AWS)
            alias_key = aws_value_index.get(resolved)
            alias_val = _strip_outer_quotes(aws_env.get(alias_key, "")) if alias_key else None

            # Caso 1: AWS tiene la misma llave que el token (mejor caso)
            if aws_same_key_val is not None:
                if aws_same_key_val == resolved:
                    items.append(
                        ComparedItem(
                            key=token_name,
                            reference_token=token,
                            reference_resolved_value=resolved,
                            aws_value=aws_same_key_val,
                            aws_alias_key=token_name,
                            status="ok",
                        )
                    )
                else:
                    d = first_diff(resolved, aws_same_key_val)
                    items.append(
                        ComparedItem(
                            key=token_name,
                            reference_token=token,
                            reference_resolved_value=resolved,
                            aws_value=aws_same_key_val,
                            aws_alias_key=token_name,
                            status="value_mismatch",
                            diff=d,
                        )
                    )
                continue

            # Caso 2: AWS NO tiene esa llave, pero sí tiene ese valor bajo otra llave (alias mismatch)
            if alias_key and alias_val == resolved and alias_key != token_name:
                items.append(
                    ComparedItem(
                        key=token_name,
                        reference_token=token,
                        reference_resolved_value=resolved,
                        aws_value=alias_val,
                        aws_alias_key=alias_key,
                        status="alias_mismatch",
                    )
                )
                continue

            # Caso 3: AWS no tiene la llave ni tiene ese valor
            items.append(
                ComparedItem(
                    key=token_name,
                    reference_token=token,
                    reference_resolved_value=resolved,
                    aws_value=None,
                    aws_alias_key=None,
                    status="missing_in_aws",
                )
            )
            resolved = _resolve_token_value(token, ci_env, cd_env, cred_env)
            if resolved is None:
                items.append(
                    ComparedItem(
                        key="(reference)",
                        reference_token=token,
                        reference_resolved_value=None,
                        status="reference_unresolved",
                    )
                )
                continue

            alias_key = aws_value_index.get(resolved)
            if alias_key:
                # si la llave en AWS NO se llama igual que el token name, es mismatch de referencia
                token_name = token[2:-1]  # NAME
                if alias_key != token_name:
                    items.append(
                        ComparedItem(
                            key="(reference)",
                            reference_token=token,
                            reference_resolved_value=resolved,
                            aws_alias_key=alias_key,
                            aws_value=_strip_outer_quotes(aws_env.get(alias_key, "")),
                            status="alias_mismatch",
                        )
                    )

        # counts
        counts: Dict[str, int] = {}
        for it in items:
            counts[it.status] = counts.get(it.status, 0) + 1

        result = CompareOnlyEscapeLambdaResult(
            lambda_name=lambda_name,
            variables_key_found_in_ci=ci_vars_key,
            variables_key_found_in_cd=cd_vars_key,
            items=items,
            counts=counts,
        )

        return CompareOnlyEscapeResponse(result=result)
