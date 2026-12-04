// Basic Consent Mode: one approved GA4 destination, loaded only after opt-in.
const initializeAnalytics = () => {
  const key = Symbol.for("MOND.analytics");
  if (window[key] || !window.MONDConsent || typeof window.gtag !== "function") return;
  window[key] = true;

  const measurementId = "G-EHS2KKDC09";
  const disableKey = `ga-disable-${measurementId}`;
  let requested = false;
  let loaded = false;
  let configured = false;
  let pending = [];
  const permitted = () => {
    const state = window.MONDConsent.getState();
    return state.choiceMade === true && state.analytics === true;
  };
  const page = document.querySelector('link[rel="canonical"]').href;
  const referrer = () => {
    try {
      return new URL(document.referrer).origin;
    } catch {
      return "";
    }
  };
  const configure = () => {
    if (!loaded || !permitted()) return;
    if (!configured) {
      configured = true;
      window.gtag("js", new Date());
      // The single config sends the standard page_view. No manual page_view.
      window.gtag("config", measurementId, {
        page_location: page,
        page_referrer: referrer(),
        allow_google_signals: false,
        allow_ad_personalization_signals: false,
      });
    }
    const events = pending;
    pending = [];
    events.forEach(([name, parameters]) => window.gtag("event", name, parameters));
  };
  const synchronize = () => {
    if (!permitted()) {
      pending = [];
      return;
    }
    if (!requested) {
      requested = true;
      const script = document.createElement("script");
      script.id = "mond-ga4-script";
      script.async = true;
      script.src = `https://www.googletagmanager.com/gtag/js?id=${measurementId}`;
      script.onload = () => {
        loaded = true;
        configure();
      };
      script.onerror = () => { pending = []; };
      document.head.appendChild(script);
    }
    configure();
  };
  // Capture runs before P4's consent update listener. Revoke disables delivery
  // before the already-loaded Google tag can process a denied-state update.
  const updateDelivery = () => { window[disableKey] = !permitted(); };
  window.addEventListener("mond:consentchange", updateDelivery, { capture: true });
  window.addEventListener("mond:consentchange", synchronize);
  updateDelivery();

  // Private event helper: only audited controls can supply editorial values.
  const allowedParameters = {
    work_filter_service: ["filter_name"],
    work_filter_industry: ["filter_name"],
    project_navigation: ["direction", "project_name", "current_project"],
    email_click: ["location"],
    cal_booking_start: ["location"],
    generate_lead: ["form_name"],
  };
  const track = (name, parameters) => {
    if (!permitted() || !Object.hasOwn(allowedParameters, name)) return;
    const clean = {};
    for (const field of allowedParameters[name]) {
      const value = parameters[field];
      if (typeof value !== "string" || !value || value.length > 100) return;
      clean[field] = value;
    }
    if (configured) window.gtag("event", name, clean);
    else if (pending.length < 20) pending.push([name, clean]);
  };
  const inquiry = document.querySelector('#project-inquiry');
  if (inquiry) {
    // The form emits this only after a positive transport acknowledgement. No field values leave here.
    inquiry.addEventListener('mond:inquiryaccepted', () => track('generate_lead', { form_name: 'project_inquiry' }));
  }
  const editorialText = (value) => value?.replace(/\s+/g, " ").trim().slice(0, 100) || "";
  const currentProject = editorialText(document.querySelector("main h1")?.textContent);
  const calDestination = "https://cal.eu/mondstudio";
  const pagePath = new URL(page).pathname;

  // Capture before the existing contact card and transition handlers. The
  // header Contact control opens the card; the separate booking link leaves it.
  window.addEventListener("click", (event) => {
    if (!event.isTrusted || event.defaultPrevented) return;
    const link = event.target.closest?.("a[href]");
    if (!link) return;
    const card = link.closest("#contact-card");
    if (link.protocol === "mailto:") {
      const location = card ? "contact_card" : link.closest("footer") ? "footer"
        : link.closest("nav") ? "navigation" : pagePath === "/about/" ? "about"
        : pagePath === "/privacy/" ? "privacy" : "contact";
      track("email_click", { location });
    } else if (link.href === calDestination && !link.matches(".bar__contact, .menu a:not(.menu__talk)")) {
      const location = card ? "contact_card" : link.closest(".call-card") ? "inquiry_card"
        : link.closest(".svc-contact, .vi-actions") ? "service_page"
        : pagePath === "/about/" ? "about" : pagePath === "/" ? "home"
        : link.closest("nav") ? "header" : "contact";
      track("cal_booking_start", { location });
    } else if (link.matches(".project-pager__prev, .project-pager__next")) {
      const project = editorialText(link.querySelector("b")?.textContent).replace(/^←\s*|\s*→$/g, "");
      track("project_navigation", {
        direction: link.matches(".project-pager__prev") ? "previous" : "next",
        project_name: project,
        current_project: currentProject,
      });
    }
  }, { capture: true });

  // Observe after Work has updated its selection. A deselection is not a new
  // filter use. The current v2 layout only exposes the service filter.
  if (pagePath === "/work/") document.addEventListener("click", (event) => {
    if (!event.isTrusted) return;
    const service = event.target.closest?.('#work-filters button[data-id][aria-pressed="true"]');
    const industry = event.target.closest?.('[data-industry-filters] button[data-filter-id][aria-pressed="true"]');
    const model = window.MOND_WORK_TAXONOMY;
    if (service) {
      const option = model?.serviceFilterOptions.find((item) => item.id === service.dataset.id);
      if (option) track("work_filter_service", { filter_name: option.label });
    } else if (industry) {
      const option = model?.taxonomies?.industries?.find((item) => item.id === industry.dataset.filterId);
      if (option) track("work_filter_industry", { filter_name: option.label });
    }
  });
  synchronize();
};

initializeAnalytics();
