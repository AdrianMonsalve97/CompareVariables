// src/components/ResultsView.jsx
import React, { useMemo, useState } from "react";

function Badge({ tone, children, title }) {
  return (
    <span className={`badge badge--${tone}`} title={title || ""}>
      {children}
    </span>
  );
}

function prettifyStatus(status) {
  const map = {
    ok: "OK",
    value_mismatch: "Valor diferente",
    key_mismatch: "Referencia/llave diferente",
    missing_in_aws: "Falta en AWS",
    missing_in_ado: "Falta en ADO",
    reference_unresolved: "Referencia no resuelta",
  };
  return map[status] || status || "—";
}

function statusTone(status) {
  if (status === "ok") return "good";
  if (status === "value_mismatch" || status === "key_mismatch") return "warn";
  if (status === "missing_in_aws" || status === "missing_in_ado" || status === "reference_unresolved") return "bad";
  return "neutral";
}

function TextBlock({ title, value }) {
  return (
    <div className="textBlock">
      <div className="textBlock__title">{title}</div>
      <pre className="textBlock__pre">{value ?? "—"}</pre>
    </div>
  );
}

function DiffBlock({ diff }) {
  if (!diff) return null;

  // Soportar ambos esquemas:
  // - viejo: left_preview/right_preview
  // - nuevo: left_full/right_full
  const left = diff.left_full ?? diff.left_preview ?? null;
  const right = diff.right_full ?? diff.right_preview ?? null;

  return (
    <div className="diffBox">
      <div className="diffBox__row">
        <Badge tone="neutral" title="Tipo de diferencia">
          {diff.kind || "diff"}
        </Badge>

        <span className="muted">pos: {diff.index ?? "—"}</span>

        {diff.pointer ? <span className="mono">{diff.pointer}</span> : null}

        {diff.note ? <span className="muted">• {diff.note}</span> : null}
      </div>

      <div className="grid2">
        <TextBlock title="ADO (diff.left_full)" value={left} />
        <TextBlock title="AWS (diff.right_full)" value={right} />
      </div>
    </div>
  );
}

export default function ResultsView({ data }) {
  const [filter, setFilter] = useState("");
  const [activeTab, setActiveTab] = useState("all"); // all | mismatches | ok | missing

  const meta = data?.meta || {};
  const result = data?.result || null;

  const normalized = useMemo(() => {
    // ✅ NUEVO: respuesta real de tu API
    if (Array.isArray(result?.items)) return result.items;

    // Compatibilidad por si llega como items directo
    if (Array.isArray(data?.items)) return data.items;

    // Compatibilidad con payload anterior (lambdas)
    const lambda = data?.lambdas?.[0];
    const merged = lambda?.only_escape || lambda?.ado_effective_vs_aws || null;
    if (Array.isArray(merged?.items)) return merged.items;

    return [];
  }, [data, result]);

  const counts = useMemo(() => {
    const c = { all: normalized.length, ok: 0, mismatches: 0, missing: 0 };
    for (const it of normalized) {
      if (it.status === "ok") c.ok += 1;
      if (it.status === "value_mismatch" || it.status === "key_mismatch" || it.status === "reference_unresolved") {
        c.mismatches += 1;
      }
      if (it.status === "missing_in_aws" || it.status === "missing_in_ado") c.missing += 1;
    }
    return c;
  }, [normalized]);

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();

    const byTab = normalized.filter((it) => {
      const s = it.status;
      if (activeTab === "mismatches") return s === "value_mismatch" || s === "key_mismatch" || s === "reference_unresolved";
      if (activeTab === "ok") return s === "ok";
      if (activeTab === "missing") return s === "missing_in_aws" || s === "missing_in_ado";
      return true;
    });

    if (!q) return byTab;

    return byTab.filter((it) => {
      const haystack = [
        it.key,
        it.aws_alias_key,
        it.reference_token,
        it.ado_value_effective,
        it.aws_value,
        it.ado_value_ci,
        it.ado_value_cd,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      return haystack.includes(q);
    });
  }, [normalized, filter, activeTab]);

  if (!data) return null;

  return (
    <div className="results">
      <div className="results__top">
        <div>
          <div className="h2">Resultados</div>

          <div className="muted">
            precedence: <span className="mono">{meta.precedence || "—"}</span> • strip_quotes:{" "}
            <span className="mono">{String(meta.strip_quotes ?? "—")}</span> • keep_whitespace:{" "}
            <span className="mono">{String(meta.keep_whitespace ?? "—")}</span>
          </div>

          {result?.lambda_name ? (
            <div className="muted">
              lambda: <span className="mono">{result.lambda_name}</span> • key CI:{" "}
              <span className="mono">{result.variables_key_found_in_ci || "—"}</span> • key CD:{" "}
              <span className="mono">{result.variables_key_found_in_cd || "—"}</span>
            </div>
          ) : null}
        </div>

        <div className="searchBox">
          <input
            className="input"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filtrar por key, alias, referencia o texto…"
          />
        </div>
      </div>

      <div className="tabs">
        <button className={`tab ${activeTab === "all" ? "tab--active" : ""}`} onClick={() => setActiveTab("all")}>
          Todos <span className="tab__count">{counts.all}</span>
        </button>
        <button className={`tab ${activeTab === "mismatches" ? "tab--active" : ""}`} onClick={() => setActiveTab("mismatches")}>
          Diferencias <span className="tab__count">{counts.mismatches}</span>
        </button>
        <button className={`tab ${activeTab === "missing" ? "tab--active" : ""}`} onClick={() => setActiveTab("missing")}>
          Faltantes <span className="tab__count">{counts.missing}</span>
        </button>
        <button className={`tab ${activeTab === "ok" ? "tab--active" : ""}`} onClick={() => setActiveTab("ok")}>
          OK <span className="tab__count">{counts.ok}</span>
        </button>
      </div>

      <div className="tableCard">
        <div className="tableHead">
          <div className="th">Key</div>
          <div className="th">Alias AWS</div>
          <div className="th">Referencia</div>
          <div className="th">Estado</div>
        </div>

        {filtered.length === 0 ? (
          <div className="empty">
            <div className="empty__title">No hay resultados</div>
            <div className="muted">Prueba cambiando el filtro o el tab.</div>
          </div>
        ) : (
          filtered.map((it, idx) => (
            <details className="row" key={`${it.key}-${idx}`}>
              <summary className="row__summary">
                <div className="td mono">{it.key || "—"}</div>
                <div className="td mono">{it.aws_alias_key || "—"}</div>
                <div className="td mono">{it.reference_token || "—"}</div>
                <div className="td">
                  <Badge tone={statusTone(it.status)}>{prettifyStatus(it.status)}</Badge>
                </div>
              </summary>

              <div className="row__content">
                <div className="grid2">
                  <TextBlock title="ADO CI (raw)" value={it.ado_value_ci} />
                  <TextBlock title="ADO CD (raw)" value={it.ado_value_cd} />
                  <TextBlock title="ADO efectivo (raw)" value={it.ado_value_effective} />
                  <TextBlock title="AWS (raw)" value={it.aws_value} />
                </div>

                <div className="grid2">
                  <TextBlock title="Referencia token (si aplica)" value={it.reference_token} />
                  <TextBlock title="Valor resuelto de referencia" value={it.reference_resolved_value} />
                </div>

                <DiffBlock diff={it.diff} />
              </div>
            </details>
          ))
        )}
      </div>
    </div>
  );
}
