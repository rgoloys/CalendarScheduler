const API_URL = import.meta.env.VITE_API_URL || "/api";

function getCookie(name) {
  return document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`))
    ?.split("=")[1];
}

export async function ensureCsrf() {
  await fetch(`${API_URL}/auth/csrf/`, { credentials: "include" });
}

export async function api(path, options = {}) {
  const method = options.method || "GET";
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    await ensureCsrf();
  }
  const response = await fetch(`${API_URL}${path}`, {
    credentials: "include",
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(!["GET", "HEAD", "OPTIONS"].includes(method)
        ? { "X-CSRFToken": decodeURIComponent(getCookie("csrftoken") || "") }
        : {}),
      ...options.headers,
    },
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      data.detail ||
      Object.entries(data)
        .map(([field, value]) => `${field}: ${Array.isArray(value) ? value.join(" ") : value}`)
        .join(" ") ||
      "Something went wrong.";
    throw new Error(message);
  }
  return data;
}

export function toQuery(params) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== "" && value !== null && value !== undefined),
  );
  return query.toString() ? `?${query}` : "";
}

