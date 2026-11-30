/** The part of Home Assistant's websocket connection that subscribes to a command's messages. */
export interface SubscribingConnection {
  subscribeMessage: <T>(callback: (message: T) => void, params: Record<string, unknown>) => Promise<() => void>;
}

/** The part of Home Assistant's frontend state the version check reads. */
export interface WatchingHass {
  connection?: SubscribingConnection;
  language?: string;
}

/** Where the integration serves its bundles now, and the words of the prompt to reload, in the page's language. */
interface FrontendVersion {
  path: string | null;
  updated: string;
  reload: string;
}

/** Where the integration serves its bundles, under a folder named for their build. */
const STATIC_PATH = "/haeo-static/";

/** The versioned path this bundle was loaded from, which moves with every build. */
export const BUNDLE_PATH = new URL(".", import.meta.url).pathname.replace(/\/$/, "");

// One subscription per page, shared by every bundle the page loaded
const WATCHING = Symbol.for("haeo.frontend-version-watch");

/**
 * Offer to reload the page once HAEO serves its bundles from a path other than the one this page loaded.
 *
 * A page left open across an upgrade keeps the bundles it loaded. Home Assistant
 * sends subscriptions again when it reconnects after the restart, so the page
 * learns the new path and shows HAEO's prompt to reload through Home Assistant's
 * notifications. A copy loaded from anywhere else, such as a dashboard
 * resource, is not the integration's to update, so it never asks.
 */
export function watchFrontendVersion(hass: WatchingHass | null | undefined, bundlePath: string = BUNDLE_PATH): void {
  const page = globalThis as Record<symbol, unknown>;
  const connection = hass?.connection;
  if (connection === undefined || page[WATCHING] === true || !bundlePath.startsWith(STATIC_PATH)) {
    return;
  }
  page[WATCHING] = true;
  let offered = false;
  connection
    .subscribeMessage<FrontendVersion>(
      ({ path, updated, reload }) => {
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
              message: updated,
              action: { text: reload, action: () => location.reload() },
              duration: -1,
              dismissable: true,
            },
          })
        );
      },
      { type: "haeo/subscribe_frontend", language: hass?.language ?? "en" }
    )
    .catch(() => {
      // Without the integration loaded there is nothing to compare against; the next hass update tries again
      page[WATCHING] = false;
    });
}
