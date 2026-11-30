/** The part of Home Assistant's websocket connection that subscribes to a command's messages. */
export interface SubscribingConnection {
  subscribeMessage: <T>(callback: (message: T) => void, params: Record<string, unknown>) => Promise<() => void>;
}

interface FrontendPath {
  path: string | null;
}

/** The versioned path this bundle was loaded from, which moves with every build. */
export const BUNDLE_PATH = new URL(".", import.meta.url).pathname.replace(/\/$/, "");

// One subscription per page, shared by every bundle the page loaded
const WATCHING = Symbol.for("haeo.frontend-version-watch");

/**
 * Offer to reload the page once HAEO serves its bundles from a path other than the one this page loaded.
 *
 * A page left open across an upgrade keeps the bundles it loaded. Home Assistant
 * sends subscriptions again when it reconnects after the restart, so the page
 * learns the new path and shows the same reload prompt Home Assistant shows for
 * its own frontend updates.
 */
export function watchFrontendVersion(
  connection: SubscribingConnection | undefined,
  bundlePath: string = BUNDLE_PATH
): void {
  const page = globalThis as Record<symbol, unknown>;
  if (connection === undefined || page[WATCHING] === true) {
    return;
  }
  page[WATCHING] = true;
  let offered = false;
  void connection.subscribeMessage<FrontendPath>(
    ({ path }) => {
      if (offered || path === null || path === bundlePath) {
        return;
      }
      offered = true;
      const target = document.querySelector("home-assistant") ?? document.body;
      target.dispatchEvent(
        new CustomEvent("hass-notification", {
          bubbles: true,
          composed: true,
          detail: {
            message: { translationKey: "ui.notification_toast.new_version_available" },
            action: { text: { translationKey: "ui.notification_toast.reload" }, action: () => location.reload() },
            duration: -1,
            dismissable: false,
          },
        })
      );
    },
    { type: "haeo/subscribe_frontend" }
  );
}
