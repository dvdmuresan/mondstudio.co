import "/assets/js/consent-state.js";
import "./consent-ui.js?v=246a1fa6bb";

// A frozen history entry may have missed storage changes in another tab.
window.addEventListener("pageshow", ({ persisted }) => {
  if (!persisted) return;
  try {
    window.dispatchEvent(new StorageEvent("storage", { storageArea: localStorage }));
  } catch {
    // The consent store already handles browsers without accessible storage.
  }
});

const development = document.querySelector('meta[name="robots"]')?.content === "noindex, nofollow";
const canonical = document.querySelector('link[rel="canonical"]');
if (location.origin === "https://www.mondstudio.co" && canonical && !development) {
  const { connectConsent } = await import("/assets/js/google-consent-mode.js");
  connectConsent();
  await import("./google-analytics.js");

  // Keep the entire inquiry flow out of session recordings.
  if (!document.getElementById("project-inquiry")) {
    await import("./microsoft-clarity.js");
  }
}
