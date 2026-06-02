import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "../api";

export function useNotifications() {
  const [notifications, setNotifications] = useState([]);
  const seen = useRef(new Set());

  const refresh = useCallback(async () => {
    try {
      const [items, settings] = await Promise.all([api("/notifications/?unread=true"), api("/settings/")]);
      setNotifications(items);
      if (settings.browser_notifications && window.Notification?.permission === "granted") {
        items.forEach((item) => {
          if (!seen.current.has(item.id)) {
            new Notification(item.title, { body: item.message });
            seen.current.add(item.id);
          }
        });
      }
    } catch {
      // Polling should stay quiet if the user signs out or the API is temporarily unavailable.
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = window.setInterval(refresh, 30000);
    window.addEventListener("focus", refresh);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", refresh);
    };
  }, [refresh]);

  async function markRead(id) {
    await api(`/notifications/${id}/read/`, { method: "PATCH", body: "{}" });
    setNotifications((items) => items.filter((item) => item.id !== id));
  }

  return { notifications, refresh, markRead };
}

