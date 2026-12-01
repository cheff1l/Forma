const base = "/api";

async function request(path, options = {}) {
  const isWrite = options.method && options.method !== "GET";
  const response = await fetch(`${base}${path}`, {
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      ...(isWrite ? { "X-CSRF-Token": window.__FORMA_CSRF__ } : {}),
      ...options.headers,
    },
    ...options,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : data?.message || "Не вдалося виконати дію. Спробуйте ще раз.",
    );
  return data;
}

export const api = {
  overview: () => request("/overview"),
  tests: () => request("/tests"),
  createTest: (body) =>
    request("/tests", { method: "POST", body: JSON.stringify(body) }),
  previewTest: (body) =>
    request("/tests/preview", { method: "POST", body: JSON.stringify(body) }),
  importPdf: (data) =>
    request("/material/pdf", { method: "POST", body: JSON.stringify({ data }) }),
  getTestEdit: (id) => request(`/tests/${id}/edit`),
  updateTest: (id, body) =>
    request(`/tests/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteTest: (id) => request(`/tests/${id}`, { method: "DELETE" }),
  attempt: (body) =>
    request("/attempts", { method: "POST", body: JSON.stringify(body) }),
  favorites: (testId) =>
    request("/favorites", { method: "POST", body: JSON.stringify({ testId }) }),
  friends: () => request("/friends"),
  friendProfile: (id) => request(`/friends/${id}/profile`),
  removeFriend: (id) => request(`/friends/${id}`, { method: "DELETE" }),
  friendRequest: (username) =>
    request("/friend-requests", {
      method: "POST",
      body: JSON.stringify({ username }),
    }),
  respondRequest: (id, action) =>
    request(`/friend-requests/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ action }),
    }),
};
