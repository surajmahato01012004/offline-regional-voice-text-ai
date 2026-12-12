import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    if (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost") {
      void navigator.serviceWorker.getRegistrations().then((regs) => regs.forEach((r) => void r.unregister()));
      if ("caches" in window) {
        void caches.keys().then((keys) => keys.forEach((k) => void caches.delete(k)));
      }
    } else {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }
  });
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
