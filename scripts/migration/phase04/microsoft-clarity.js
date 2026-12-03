const key = Symbol.for("MOND.clarity");
if (!window[key]) {
  window[key] = true;
  let requested = false;
  let stopped = false;
  let lastAdvertising;
  const synchronize = () => {
    const { choiceMade, analytics, advertising } = window.MONDConsent.getState();
    const permitted = choiceMade && analytics;
    if (stopped || (!requested && !permitted)) return;
    if (permitted && lastAdvertising === advertising) return;

    window.clarity ||= function () {
      (window.clarity.q ||= []).push(arguments);
    };
    window.clarity("consentv2", {
      analytics_Storage: permitted ? "granted" : "denied",
      ad_Storage: permitted && advertising ? "granted" : "denied",
    });
    lastAdvertising = advertising;

    if (!permitted) {
      // Denying cookies alone can restart limited collection. Stop the instance,
      // then replace the document when the denied choice will survive the reload.
      stopped = true;
      try {
        window.clarity("stop");
      } catch {
        // Still unload the hosted recorder if its stop command is unavailable.
      }
      try {
        const saved = JSON.parse(localStorage.getItem("mond_cookie_consent"));
        if (!saved || saved.analytics === false) location.reload();
      } catch {
        // With storage blocked, keep the in-memory denial and stopped recorder.
      }
      return;
    }
    if (requested) return;
    requested = true;
    const script = document.createElement("script");
    script.id = "mond-clarity-script";
    script.async = true;
    script.src = "https://www.clarity.ms/tag/z8du4dnxk5";
    document.head.appendChild(script);
  };
  window.addEventListener("mond:consentchange", synchronize);
  synchronize();
}
