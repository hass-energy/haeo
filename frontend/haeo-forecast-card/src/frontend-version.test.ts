import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { watchFrontendVersion } from "./frontend-version";
import type { SubscribingConnection } from "./frontend-version";

const WATCHING = Symbol.for("haeo.frontend-version-watch");

const WORDS = { updated: "HAEO has been updated.", reload: "Reload" };

function connection(paths: (string | null)[]): SubscribingConnection & { subscribeMessage: ReturnType<typeof vi.fn> } {
  return {
    subscribeMessage: vi.fn((callback: (message: { path: string | null; updated: string; reload: string }) => void) => {
      for (const path of paths) {
        callback({ path, ...WORDS });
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
    watchFrontendVersion({ connection: watched, language: "de" }, "/local/haeo");

    expect(watched.subscribeMessage).not.toHaveBeenCalled();
    expect(prompts).toHaveLength(0);
  });

  it("subscribes again after a subscription the integration could not take", async () => {
    const refused = { subscribeMessage: vi.fn().mockRejectedValue(new Error("unknown_command")) };
    const later = connection([]);

    watchFrontendVersion({ connection: refused, language: "de" }, "/haeo-static/old");
    await Promise.resolve();
    await Promise.resolve();
    watchFrontendVersion({ connection: later, language: "de" }, "/haeo-static/old");

    expect(later.subscribeMessage).toHaveBeenCalled();
  });

  it("offers HAEO's own reload prompt, in the page's language, once the bundles are served from another path", () => {
    watchFrontendVersion(
      { connection: connection(["/haeo-static/old", "/haeo-static/new", "/haeo-static/new"]), language: "de" },
      "/haeo-static/old"
    );

    expect(prompts).toHaveLength(1);
    expect(prompts[0]?.detail).toMatchObject({
      message: WORDS.updated,
      action: { text: WORDS.reload },
      dismissable: true,
    });
  });

  it("stays quiet while the bundles are current or not served", () => {
    watchFrontendVersion({ connection: connection(["/haeo-static/old", null]), language: "de" }, "/haeo-static/old");

    expect(prompts).toHaveLength(0);
  });

  it("subscribes once for every bundle on the page", () => {
    const first = connection([]);
    const second = connection([]);

    watchFrontendVersion({ connection: first, language: "de" }, "/haeo-static/old");
    watchFrontendVersion({ connection: second, language: "de" }, "/haeo-static/old");

    expect(first.subscribeMessage).toHaveBeenCalledWith(expect.any(Function), {
      type: "haeo/subscribe_frontend",
      language: "de",
    });
    expect(second.subscribeMessage).not.toHaveBeenCalled();
  });
});
