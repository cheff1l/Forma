import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";

// Account access is checked by the Python backend before loading the demo tests.
try {
  const response = await fetch("/session", { credentials: "same-origin" });
  if (response.status === 401) {
    window.location.replace("/login");
    throw new Error("Потрібен вхід");
  }
  if (!response.ok) throw new Error("Сервер облікових записів недоступний");
  const session = await response.json();
  window.__FORMA_ACCOUNT__ = session.user;
  window.__FORMA_CSRF__ = session.csrf;
  window.__FORMA_EVENTS__ = session.recent_events ?? [];
  window.__FORMA_SESSIONS__ = Array.isArray(session.sessions) ? session.sessions : null;
} catch (error) {
  if (error.message !== "Потрібен вхід") {
    document.getElementById("root").textContent =
      `${error.message}. Запустіть backend: python backend/app.py`;
  }
  throw error;
}

// The real PostgreSQL API is the default. The old browser demo remains opt-in.
if (import.meta.env.VITE_USE_MOCKS === "1") {
  const [{ setupWorker }, { handlers }] = await Promise.all([
    import("msw/browser"),
    import("./mocks/handlers"),
  ]);
  await setupWorker(...handlers).start({
    onUnhandledRequest: "bypass",
    quiet: true,
  });
}
const { default: App } = await import("./App.jsx");
ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
