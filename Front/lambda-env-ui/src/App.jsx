// src/App.jsx
import React, { useMemo, useState } from "react";
import "./App.css";
import FileField from "./components/FileField.jsx";
import ResultsView from "./components/ResultsView.jsx";
import { compareOnlyEscape } from "./api/envCompareApi.js";

export default function App() {
  const [lambdaName, setLambdaName] = useState("ApiLambdaActivarPrePagoGet");

  const [ciFile, setCiFile] = useState(null);
  const [cdFile, setCdFile] = useState(null);
  const [awsFile, setAwsFile] = useState(null);
  const [credentialsbdFile, setCredentialsbdFile] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const canRun = useMemo(() => {
    return Boolean(lambdaName && ciFile && cdFile && awsFile && credentialsbdFile);
  }, [lambdaName, ciFile, cdFile, awsFile, credentialsbdFile]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);

    if (!canRun) {
      setError("Te faltan archivos o el nombre de la lambda.");
      return;
    }

    try {
      setLoading(true);
      const data = await compareOnlyEscape({
        lambdaName,
        ciFile,
        cdFile,
        awsFile,
        credentialsbdFile,
      });
      setResult(data);
    } catch (err) {
      setError(err?.message || "Error desconocido");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setCiFile(null);
    setCdFile(null);
    setAwsFile(null);
    setCredentialsbdFile(null);
    setResult(null);
    setError("");
  };

  return (
    <div className="page">
      <header className="topbar">
        <div className="topbar__inner">
          <div className="brand">
            <div className="brand__logo">λ</div>
            <div>
              <div className="brand__title">Lambda Env Compare</div>
              <div className="brand__subtitle">CI vs CD vs AWS (solo-escape + referencias + valores)</div>
            </div>
          </div>

          <div className="topbar__right">
            <div className="pill">
              API: <span className="mono">{import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}</span>
            </div>
          </div>
        </div>
      </header>

      <main className="container">
        <section className="hero">
          <div className="hero__left">
            <h1>Comparación exacta de variables</h1>
            <p className="muted">
              Subes los 4 archivos: <span className="mono">CI</span>, <span className="mono">CD</span>,{" "}
              <span className="mono">AWS</span>, <span className="mono">credentialsbd</span>. El backend te devuelve
              diferencias de <b>referencia</b> (alias) y <b>valor</b> (incluyendo espacios).
            </p>

            <div className="tips">
              <div className="tip">
                <div className="tip__title">Tip</div>
                <div className="tip__text">
                  Si el backend corre local, usa CORS o (mejor) un proxy Vite. Te dejo snippet abajo si lo necesitas.
                </div>
              </div>
              <div className="tip">
                <div className="tip__title">Importante</div>
                <div className="tip__text">
                  El 4to archivo debe enviarse con el key: <span className="mono">credentialsbd_file</span>.
                </div>
              </div>
            </div>
          </div>

          <div className="hero__right">
            <form onSubmit={handleSubmit} className="panel">
              <div className="panel__head">
                <div className="panel__title">Entrada</div>
                <div className="panel__subtitle">Asegúrate que el nombre de la lambda sea exacto</div>
              </div>

              <div className="field">
                <label className="label">
                  lambda_name <span className="req">*</span>
                </label>
                <input
                  className="input input--big"
                  value={lambdaName}
                  onChange={(e) => setLambdaName(e.target.value)}
                  placeholder="ApiLambdaActivarPrePagoGet"
                />
              </div>

              <div className="stack">
                <FileField
                  label="Archivo CI"
                  hint="Ej: .env.azure.ci"
                  accept=".env,.txt,*"
                  file={ciFile}
                  onChange={setCiFile}
                  required
                />

                <FileField
                  label="Archivo CD"
                  hint="Ej: .env.azure.cd"
                  accept=".env,.txt,*"
                  file={cdFile}
                  onChange={setCdFile}
                  required
                />

                <FileField
                  label="Archivo AWS"
                  hint="Ej: .env.aws.<lambda>"
                  accept=".env,.txt,*"
                  file={awsFile}
                  onChange={setAwsFile}
                  required
                />

                <FileField
                  label="Archivo credentialsbd"
                  hint="Ej: .env.credencialsbd (refs tipo $(TOKEN_...))"
                  accept=".env,.txt,*"
                  file={credentialsbdFile}
                  onChange={setCredentialsbdFile}
                  required
                />
              </div>

              {error ? <div className="alert alert--bad">{error}</div> : null}

              <div className="actions">
                <button type="button" className="btn btn--ghost" onClick={handleReset} disabled={loading}>
                  Limpiar todo
                </button>

                <button type="submit" className="btn btn--primary btn--big" disabled={!canRun || loading}>
                  {loading ? "Comparando…" : "Comparar"}
                </button>
              </div>

              {!canRun ? (
                <div className="muted small">
                  Te faltan:{" "}
                  {[
                    !lambdaName ? "lambda_name" : null,
                    !ciFile ? "CI" : null,
                    !cdFile ? "CD" : null,
                    !awsFile ? "AWS" : null,
                    !credentialsbdFile ? "credentialsbd" : null,
                  ]
                    .filter(Boolean)
                    .join(", ")}
                </div>
              ) : null}
            </form>
          </div>
        </section>

        <section className="section">
          {result ? <ResultsView data={result} /> : <div className="placeholder">Aquí te salen los resultados apenas compares.</div>}
        </section>
      </main>

      <footer className="footer">
        <div className="container footer__inner">
          <div className="muted small">
            Hecho para validar <span className="mono">alias/referencias</span> y <span className="mono">valores exactos</span> (incluye espacios).
          </div>
        </div>
      </footer>
    </div>
  );
}
