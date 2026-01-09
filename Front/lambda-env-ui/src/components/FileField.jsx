// src/components/FileField.jsx
import React, { useRef } from "react";

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return "";
  const units = ["B", "KB", "MB", "GB"];
  let size = bytes;
  let unitIndex = 0;
  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex += 1;
  }
  return `${size.toFixed(size >= 10 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

export default function FileField({ label, hint, accept, file, onChange, required }) {
  const inputRef = useRef(null);

  const handlePick = () => {
    if (inputRef.current) inputRef.current.click();
  };

  const handleChange = (e) => {
    const f = e.target.files && e.target.files[0] ? e.target.files[0] : null;
    onChange(f);
  };

  const handleClear = () => {
    if (inputRef.current) inputRef.current.value = "";
    onChange(null);
  };

  return (
    <div className="card">
      <div className="card__header">
        <div className="card__title">
          {label} {required ? <span className="req">*</span> : null}
        </div>
        {hint ? <div className="card__hint">{hint}</div> : null}
      </div>

      <div className="fileRow">
        <input ref={inputRef} className="hiddenInput" type="file" accept={accept} onChange={handleChange} />

        <button type="button" className="btn btn--primary" onClick={handlePick}>
          Seleccionar archivo
        </button>

        <div className={`filePill ${file ? "filePill--ok" : ""}`}>
          <div className="filePill__name">{file ? file.name : "Sin archivo"}</div>
          <div className="filePill__meta">{file ? formatBytes(file.size) : "—"}</div>
        </div>

        <button type="button" className="btn btn--ghost" onClick={handleClear} disabled={!file}>
          Limpiar
        </button>
      </div>
    </div>
  );
}
