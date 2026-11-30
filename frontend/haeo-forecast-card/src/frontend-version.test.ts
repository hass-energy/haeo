import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { watchFrontendVersion } from "./frontend-version";
import type { SubscribingConnection } from "./frontend-version";

const WATCHING = Symbol.for("haeo.frontend-version-watch");

function connection(paths: (string | null)[]): SubscribingConnection & { subscribeMessage: ReturnType<typeof vi.fn> } {
  return {
    subscribeMessage: vi.fn((callback: (message: { path: string | null }) => void) => {
      for (const path of paths) {
        callback({ path });
      }
      return Promise.resolve(() => undefined);
    }),
  } as SubscribingConnection & { subscribeMessage: ReturnType<typeof vi.fn> };
}

let prompts: CustomEvent[];
const listen = (event: Event): void => {
  prompts.push(event as CustomEvent);
};

beforeEach(() => {
  prompts = [];
  document.addEventListener("hass-notification", listen);
});

afterEach(() => {
  document.removeEventListener("hass-notification", listen);
  delete (globalThis as Record<symbol, unknown>)[WATCHING];
});

describe("watchFrontendVersion", () => {
  it("leaves a copy loaded from outside the integration's static path alone", () => {
    const watched = connection(["/haeo-static/new"]);
    watchFrontendVersion(watched, "/local/haeo");

    expect(watched.subscribeMessage).not.toHaveBeenCalled();
    expect(prompts).toHaveLength(0);
  });

  it("subscribes again after a subscription the integration could not take", async () => {
    const refused = { subscribeMessage: vi.fn().mockRejectedValue(new Error("unknown_command")) };
    const later = connection([]);

    watchFrontendVersion(refused, "/haeo-static/old");
    await Promise.resolve();
    await Promise.resolve();
    watchFrontendVersion(later, "/haeo-static/old");

    expect(later.subscribeMessage).toHaveBeenCalled();
  });

  it("offers Home Assistant's reload prompt once the bundles are served from another path", () => {
    watchFrontendVersion(connection(["/haeo-static/old", "/haeo-static/new", "/haeo-static/new"]), "/haeo-static/old");

    expect(prompts).toHaveLength(1);
    expect(prompts[0]?.detail).toMatchObject({
      message: { translationKey: "ui.notification_toast.new_version_available" },
      action: { text: { translationKey: "ui.notification_toast.reload" } },
      dismissable: false,
    });
  });

  it("stays quiet while the bundles are current or not served", () => {
    watchFrontendVersion(connection(["/haeo-static/old", null]), "/haeo-static/old");

    expect(prompts).toHaveLength(0);
  });

  it("subscribes once for every bundle on the page", () => {
    const first = connection([]);
    const second = connection([]);

    watchFrontendVersion(first, "/haeo-static/old");
    watchFrontendVersion(second, "/haeo-static/old");

    expect(first.subscribeMessage).toHaveBeenCalledWith(expect.any(Function), { type: "haeo/subscribe_frontend" });
    expect(second.subscribeMessage).not.toHaveBeenCalled();
  });
});
