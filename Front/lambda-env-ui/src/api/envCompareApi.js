// src/api/envCompareApi.js
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function requestJson(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`HTTP ${res.status} - ${text || res.statusText}`);
  }
  return res.json();
}

export async function compareOnlyEscape({ lambdaName, ciFile, cdFile, awsFile, credentialsbdFile }) {
  const formData = new FormData();
  formData.append("ci_file", ciFile);
  formData.append("cd_file", cdFile);
  formData.append("aws_file", awsFile);
  formData.append("credentialsbd_file", credentialsbdFile);

  const url = `${BASE_URL}/compare/only-escape?lambda_name=${encodeURIComponent(lambdaName)}`;

  return requestJson(url, {
    method: "POST",
    body: formData,
  });
}
