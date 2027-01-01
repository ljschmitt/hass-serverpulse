// The dashboard card can be loaded on its own, without the admin panel.
const englishStates = new Map([
  ["Verfügbar", "Available"],
  ["Pausiert", "Paused"],
  ["Wartung", "Maintenance"],
  ["Störung", "Down"],
  ["Unbekannt", "Unknown"],
  ["Standort unklar", "Site connectivity uncertain"],
  ["Verdacht", "Suspected failure"],
  ["Erste Prüfung", "First check"],
  ["Zeitüberschreitung", "Timeout"],
  ["DNS-Fehler", "DNS error"],
  ["TLS-Fehler", "TLS error"],
  ["Verbindungsfehler", "Connection error"],
  ["Ziel gesperrt oder ungültige HTTP-Antwort", "Blocked target or invalid HTTP response"],
  ["Ungültige Nextcloud-Antwort", "Invalid Nextcloud response"],
  ["Unvollständige Nextcloud-Statusdaten", "Incomplete Nextcloud status"],
  ["Nextcloud nicht installiert", "Nextcloud is not installed"],
  ["Nextcloud im Wartungsmodus", "Nextcloud is in maintenance mode"],
  ["Datenbankupgrade erforderlich", "Database upgrade required"],
  ["Textmerkmal fehlt", "Required text not found"],
  ["Weiterleitung gesperrt – endgültige URL angeben", "Redirect blocked – enter the final URL"],
  ["unknown", "Unknown"],
  ["unavailable", "Unavailable"],
]);
function displayEnglish(text) {
  return englishStates.get(text) ??
    text?.replace(/^Unerwarteter HTTP-Status /, "Unexpected HTTP status ");
}

/** Read only, automatically follows stable target identifiers. */
class ServerPulseCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }
  static getStubConfig() {
    return { title: "ServerPulse" };
  }
  setConfig(config) {
    this.config = config;
    this.previous = null;
    this.render();
  }
  set hass(value) {
    this._hass = value;
    this.render();
  }
  getCardSize() {
    return 2 + Math.ceil((this.count || 0) * 1.15);
  }
  render() {
    if (!this._hass || !this.config) return;
    const language = this._hass.locale?.language || this._hass.language || "de";
    const english = !language.toLowerCase().startsWith("de");
    const rows = Object.values(this._hass.states).filter(
      (s) =>
        s.entity_id.startsWith("sensor.") &&
        s.attributes.monitor_target &&
        (this.config.show_references || s.attributes.profile !== "reference") &&
        (!this.config.entities || this.config.entities.includes(s.entity_id)),
    );
    const urgent = (s) =>
      s.attributes.incident_since ||
      s.state === "Störung" ||
      s.state === "Standort unklar";
    rows.sort(
      (a, b) =>
        Number(!!urgent(b)) - Number(!!urgent(a)) ||
        a.attributes.target_name.localeCompare(b.attributes.target_name),
    );
    const signature = language + JSON.stringify(
      rows.map((s) => [s.entity_id, s.state, s.attributes]),
    );
    if (signature === this.previous) return;
    this.previous = signature;
    this.count = rows.length;
    this.shadowRoot.innerHTML = `<style>
      ha-card{display:block;padding:18px;color:var(--primary-text-color);background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:var(--ha-card-border-radius,14px)}
      h2{font-size:19px;margin:0}header,button{display:flex;align-items:center;justify-content:space-between;gap:12px}
      header{margin-bottom:10px}small{display:block;color:var(--secondary-text-color,#617687);font-weight:400;margin-top:3px}
      button{cursor:pointer;width:100%;padding:13px 0;border:none;border-top:1px solid var(--divider-color,#dce5ea);text-align:left;background:none;color:inherit;font:inherit}
      span{min-width:0;overflow-wrap:anywhere}button:focus-visible{outline:2px solid var(--primary-color)}
      b{white-space:nowrap;font-size:13px}.ok{color:var(--success-color,#087768)}.bad{color:var(--error-color,#b63747)}
    </style><ha-card><header><h2></h2><small></small></header></ha-card>`;
    const card = this.shadowRoot.querySelector("ha-card");
    card.querySelector("h2").textContent =
      this.config.title || "ServerPulse";
    card.querySelector("small").textContent = rows.length
      ? rows.filter((s) => s.state === "Verfügbar").length +
        " / " +
        rows.length +
        (english ? " available" : " verfügbar")
      : english ? "No targets" : "Keine Ziele";
    for (const s of rows) {
      const a = s.attributes;
      const button = document.createElement("button");
      button.innerHTML = "<span><strong></strong><small></small></span><b></b>";
      button.querySelector("strong").textContent = a.target_name;
      const date = a.last_check
        ? new Date(a.last_check * 1000).toLocaleString(english ? "en-US" : "de-DE", {
            timeZone: this._hass.config.time_zone,
            dateStyle: "short",
            timeStyle: "short",
          })
        : english ? "No checks yet" : "Noch keine Prüfung";
      button.querySelector("small").textContent = [
        english ? displayEnglish(a.reason) : a.reason,
        a.response_ms != null ? a.response_ms + " ms" : "",
        date,
      ]
        .filter(Boolean)
        .join(" · ");
      const badge = button.querySelector("b");
      badge.textContent = english ? displayEnglish(s.state) :
        { unavailable: "Nicht verfügbar", unknown: "Unbekannt" }[s.state] ||
        s.state;
      badge.className = urgent(s) ? "bad" : s.state === "Verfügbar" ? "ok" : "";
      button.onclick = () =>
        this.dispatchEvent(
          new CustomEvent("hass-more-info", {
            detail: { entityId: s.entity_id },
            bubbles: true,
            composed: true,
          }),
        );
      card.append(button);
    }
  }
}
if (!customElements.get("serverpulse-card")) {
  customElements.define("serverpulse-card", ServerPulseCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "serverpulse-card",
    name: "ServerPulse",
    description: navigator.language.startsWith("de")
      ? "Dienste, Störungen und Antwortzeiten"
      : "Services, incidents and response times",
    preview: true,
  });
}
