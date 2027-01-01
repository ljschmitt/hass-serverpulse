const englishMessages = new Map([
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
  ["Erfolg", "Success"],
  ["Fehler", "Error"],
  ["Pause", "Pause"],
  ["Lücke", "Gap"],
  ["Standort", "Site"],
  ["Erinnerung", "Reminder"],
  ["Entwarnung", "Resolved"],
  ["Standortprüfung", "Site check"],
  ["Zertifikatswarnung", "Certificate warning"],
  ["Zertifikat erneuert", "Certificate renewed"],
  ["Verbindung am Messstandort unklar", "Monitoring site connectivity uncertain"],
  ["Prüfung nicht bereit", "Checks unavailable"],
  ["Benachrichtigung nicht bereit", "Notifications unavailable"],
  ["Datenpflege nicht bereit", "Database cleanup unavailable"],
  ["Fehler im Prüflauf", "Check failed"],
  ["HA-Sicherung läuft. Prüfungen, Meldungen und Änderungen pausieren vorübergehend.", "Home Assistant backup in progress. Checks, notifications and changes are paused."],
  ["Speicherreserve erreicht. Älteste Messwerte entfallen. Bei Platzmangel wird der Verlauf ausgesetzt.", "Storage reserve reached. The oldest samples are removed. History pauses if space runs out."],
  ["HA-Sicherung läuft. Bitte nach der Sicherung erneut versuchen.", "Backup in progress. Try again after it completes."],
  ["ServerPulse nicht bereit.", "ServerPulse is not ready."],
  ["Aktion fehlgeschlagen. Eingabe und Verbindung prüfen.", "Action failed. Check your input and connection."],
  ["Datum prüfen.", "Check the date."],
  ["Ungültiges Push-Ziel.", "Invalid notification recipient."],
  ["Text ungültig oder zu lang.", "Invalid text or text too long."],
  ["Name und Prüfprofil angeben.", "Provide a name and a check profile."],
  ["Ziel nicht gefunden.", "Target not found."],
  ["Maximal zwei aktive Referenzen auswählen.", "Select up to two active references."],
  ["Getrennte Referenzhosts wählen.", "Choose different reference hosts."],
  ["Offenen Vorfall zuerst klären oder neues Ziel anlegen.", "Resolve the open incident first or create a new target."],
  ["Gültigen Zeitraum mit Ende in der Zukunft wählen.", "Choose a valid period ending in the future."],
  ["Keine Gruppe zugewiesen.", "No group assigned."],
  ["Eingabedaten fehlen.", "Missing input."],
  ["Push-Ziel ist nicht eingerichtet.", "Notification recipient is not configured."],
  ["Ziel vor einem Test ausdrücklich aktivieren.", "Enable the target before testing."],
  ["Prüfung läuft bereits.", "A check is already running."],
  ["Empfänger auswählen.", "Select recipients."],
  ["Weiterleitungen werden nicht verfolgt.", "Redirects are not followed."],
  ["HTTP 200 erforderlich.", "HTTP 200 is required."],
  ["Textmerkmal der Anmeldeseite fehlt.", "Enter text from the sign-in page."],
  ["Aktivierung fehlt.", "Select whether to activate checks."],
  ["Die dringende Warnung muss später liegen.", "The urgent threshold must be lower than the warning threshold."],
  ["URL ohne Anmeldedaten, Parameter, Fragmente oder Sonderzeichen angeben.", "Enter a URL without credentials, parameters, fragments or special characters."],
  ["Ungültige Adresse oder Portnummer.", "Invalid address or port number."],
  ["Vollständige HTTP- oder HTTPS-Adresse angeben.", "Enter a full HTTP or HTTPS address."],
  ["Dieses Profil verlangt HTTPS.", "This profile requires HTTPS."],
  ["Öffentlichen DNS-Namen angeben.", "Enter a public DNS name."],
  ["Nur öffentliche Zieladressen sind zulässig.", "Only public target addresses are allowed."],
  ["Übersetzte Adressen sind gesperrt.", "Translated addresses are blocked."],
  ["Das Speicherlimit muss zwischen 8 und 4096 MB liegen.", "The storage limit must be between 8 and 4096 MB."],
  ["Die Datenbank passt nicht in das gewählte Limit.", "The database exceeds the selected limit."],
  ["Verkleinerung bitte bestätigen. Älteste Messwerte können entfallen.", "Confirm the reduction. Old samples may be lost."],
  ["Verkleinerung fehlgeschlagen. Freien Speicher prüfen.", "Unable to reduce the database size. Check free space."],
  ["Zu wenig Platz für Vorfälle und Einstellungen. Bitte ein größeres Limit wählen.", "Insufficient space for incidents and settings. Select a larger limit."],
]);

// Keep entity states, user data and the WebSocket protocol language independent.
function messageEn(value) {
  if (!value) return value;
  if (englishMessages.has(value)) return englishMessages.get(value);
  return value
    .replace(/^Unerwarteter HTTP-Status /, "Unexpected HTTP status ")
    .replace(/^(\w+) muss zwischen (\d+) und (\d+) liegen\.$/, "$1 must be between $2 and $3.");
}

class ServerPulsePanel extends HTMLElement {
  set hass(value) {
    const language = value.locale?.language || value.language || "de";
    if (this.active && this.language !== language) {
      this.cleanup?.();
      this.active = false;
    }
    this.language = language;
    this._hass = value;
    this.mount();
    const menu = this.shadowRoot?.querySelector("ha-menu-button");
    if (menu) menu.hass = value;
  }
  get hass() {
    return this._hass;
  }
  connectedCallback() {
    this.mount();
  }
  disconnectedCallback() {
    this.cleanup?.();
    this.active = false;
  }
  mount() {
    if (!this.isConnected || !this.hass || this.active) return;
    this.active = true;
    const host = this;
    const english = !this.language.toLowerCase().startsWith("de");
    const locale = english ? "en-US" : "de-DE";
    const tr = (de, en) => english ? en : de;
    const msg = (value) => english ? messageEn(value) : value;
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>:host {display:block;box-sizing:border-box;height:100%;overflow:auto;color-scheme:light;
  font:
    15px/1.5 "Segoe UI",
    system-ui,
    sans-serif;
  color: #142f40;
  background: #f4f7f9;
  --line: #dce4e9;
  --soft: #516a7b;
  --green: #076e60;
}
* {
  box-sizing: border-box;
}
:host,
h1,
h2,
h3,
p {
  margin: 0;
}
header,
.card,
dialog,
button,
input,
select {
  background: white;
}
header {
  border-bottom: 1px solid var(--line);
}
.wrap {
  width: min(1190px, 93%);
  margin: auto;
}
.bar,
.heading,
.title,
.brand,
.actions,
.row,
.pair {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
header .bar {
  min-height: 74px;
}
.brand {
  font-size: 18px;
  font-weight: 720;
  letter-spacing: -0.4px;
}
.brand span {
  border-left: 1px solid var(--line);
  font-size: 16px;
  font-weight: 500;
  letter-spacing: 0;
  padding-left: 13px;
  color: var(--soft);
}
button,
input,
select {
  font: inherit;
  color: inherit;
  border: 1px solid #cdd9e0;
  border-radius: 8px;
  padding: 9px 13px;
  max-width: 100%;
}
button {
  font-weight: 600;
  cursor: pointer;
  font-size: 14px;
}
button:hover,
.row:hover {
  background: #edf5f5;
}
button:focus-visible,
input:focus-visible,
select:focus-visible {
  outline: 3px solid #70bdec;
  outline-offset: 1px;
}
.primary {
  background: var(--green);
  color: white;
  border-color: transparent;
}
.primary:hover {
  background: #065246;
}
.heading {
  margin: 36px 0 26px;
}
.label,
small,
.hint,
.cols {
  color: var(--soft);
  font-size: 13px;
}
.label {
  font-weight: 550;
}
h1 {
  font-size: clamp(25px, 3.8vw, 36px);
  letter-spacing: -1.1px;
  line-height: 1.28;
  margin-top: 3px;
}
h2 {
  font-size: 18px;
  letter-spacing: -0.3px;
}
h3 {
  font-size: 15px;
}
main {
  padding-bottom: 50px;
}
.card {
  border-radius: 14px;
  border: 1px solid var(--line);
  overflow: hidden;
  box-shadow: 0 2px 3px #142f4004;
}
#summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin: 18px 0 25px;
}
.metric {
  position: relative;
  text-align: left;
  font-weight: 400;
  padding: 18px 22px;
}
.metric:hover {
  border-color: var(--green);
}
.metric[aria-pressed="true"] {
  background: #e8f5f1;
  border-color: var(--green);
  box-shadow: inset 0 0 0 1px var(--green);
  color: #065246;
}
.metric[aria-pressed="true"] span {
  color: inherit;
}
.metric[aria-pressed="true"]::after {
  content: "";
  position: absolute;
  right: 18px;
  bottom: 23px;
  width: 6px;
  height: 12px;
  border: solid var(--green);
  border-width: 0 2px 2px 0;
  transform: rotate(45deg);
}
.metric b {
  display: block;
  font-size: 32px;
  line-height: 1.25;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}
.metric span {
  font-size: 14px;
  color: var(--soft);
}
.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 305px;
  gap: 26px;
}
.title,
aside h2 {
  height: 46px;
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}
.title select {
  font-size: 13px;
  max-width: 60%;
}
.row {
  width: 100%;
  text-align: left;
  border: none;
  border-radius: 0;
  padding: 16px 18px;
  font-weight: 400;
}
.row + .row,
.cols + .row,
.pair + .pair {
  border-top: 1px solid #e8eef2;
}
#services .row,
.cols {
  display: grid;
  grid-template-columns: minmax(0, 1.8fr) minmax(109px, 1fr) 0.85fr 1fr;
  gap: 10px;
}
.cols {
  padding: 12px 18px;
  background: #fafbfc;
  font-weight: 600;
  font-size: 12px;
}
.row b,
.row small,
.pair b,
.pair small {
  display: block;
  overflow-wrap: anywhere;
  white-space: normal;
}
.row b {
  font-size: 15px;
  font-weight: 630;
}
.row small {
  font-size: 12px;
}
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 650;
  padding: 4px 8px;
  background: #eef2f5;
  color: #516576;
  width: fit-content;
}
.badge:before {
  content: "";
  width: 7px;
  height: 7px;
  background: currentColor;
  border-radius: 50%;
  flex: none;
}
.good {
  color: #056555;
  background: #def6eb;
}
.checking {
  color: #17557a;
  background: #e5f3fd;
}
.bad {
  color: #9e2d38;
  background: #ffe8e7;
}
.warn {
  color: #875105;
  background: #fff2d6;
}
aside .hint,
#alerts,
.empty,
.notice {
  padding: 16px 18px;
}
.notice {
  margin: 8px 0;
  border-radius: 10px;
  overflow-wrap: anywhere;
}
aside .card + h2 {
  margin-top: 16px;
}
aside .hint {
  border-bottom: 1px solid var(--line);
  background: #fafbfc;
}
#alerts p {
  margin: 6px 0 12px;
}
#alerts h3 {
  overflow-wrap: anywhere;
}
.devices {
  min-width: 0;
  margin: 0;
  padding: 8px 12px 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
}
.devices legend {
  font-weight: 600;
  font-size: 13px;
}
.device-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(210px, 100%), 1fr));
  gap: 6px;
  max-height: 200px;
  overflow: auto;
  padding: 3px;
}
.device-list label {
  display: flex;
  align-items: center;
  min-height: 42px;
  padding: 8px;
  border-radius: 7px;
  border: 1px solid var(--line);
  overflow-wrap: anywhere;
  cursor: pointer;
}
.device-list label:has(:checked) {
  background: #e8f5f1;
  border-color: var(--green);
}
.device-list input[type="checkbox"] {
  margin: 0 10px 0 0;
  flex: none;
  width: 17px;
  height: 17px;
}
.devices .hint {
  margin: 6px 3px 0;
}
.storage {
  border-top: 1px solid var(--line);
  padding-top: 14px;
}
.storage .pair {
  padding: 0;
  margin-bottom: 6px;
}
.storage progress {
  display: block;
  width: 100%;
  height: 9px;
  margin-bottom: 8px;
  accent-color: var(--green);
}
#customLimit[hidden] {
  display: none;
}
.actions {
  justify-content: flex-end;
  flex-wrap: wrap;
  margin-top: 20px;
  gap: 8px;
}
.danger,
#error {
  color: #a12938;
}
dialog {
  --inset: 24px;
  padding: 0;
  width: min(620px, 96%);
  max-height: 92dvh;
  overflow: hidden;
  border: 0;
  border-radius: 16px;
  box-shadow: 0 26px 100px #04232b26;
  color: inherit;
}
dialog[open] {
  display: flex;
  flex-direction: column;
}
dialog::backdrop {
  background: #122c4066;
}
dialog .bar {
  flex: none;
  padding: 14px var(--inset);
  border-bottom: 1px solid var(--line);
}
#modalTitle {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
#modalBody {
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 18px var(--inset) var(--inset);
}
#close {
  flex: none;
  width: 44px;
  height: 44px;
  padding: 0;
  border: none;
  font-size: 17px;
}
label {
  font-size: 13px;
  display: block;
  font-weight: 600;
}
label input,
label select {
  display: block;
  margin-top: 5px;
  width: 100%;
  font-size: 15px;
  font-weight: 400;
}
input[type="checkbox"] {
  display: inline;
  width: auto;
  margin-right: 8px;
  accent-color: var(--green);
}
.fields {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.wide {
  grid-column: 1/-1;
}
.pair {
  padding: 9px 0;
  font-size: 14px;
}
.pair span:first-child {
  color: var(--soft);
}
.pair b {
  text-align: right;
  max-width: 68%;
  font-weight: 600;
}
dialog h3 {
  margin: 18px 0 6px;
}
.history {
  max-height: 225px;
  overflow: auto;
}
#error:not(:empty) {
  margin-top: 15px;
}
#toast:not(:empty) {
  position: fixed;
  bottom: 18px;
  left: 50%;
  transform: translateX(-50%);
  background: #102e3a;
  color: white;
  padding: 13px 20px;
  border-radius: 12px;
  box-shadow: 0 4px 18px #142f4022;
}
@media (max-width: 980px) {
  .layout {
    grid-template-columns: 1fr;
  }
  aside {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }
  aside h2 {
    grid-row: 1;
    margin: 0 !important;
  }
}
@media (max-width: 680px) {
  .brand span,
  .cols {
    display: none;
  }
  .brand {
    font-size: 16px;
  }
  .heading {
    flex-wrap: wrap;
    gap: 16px;
    margin: 24px 0 16px;
  }
  .metric {
    padding: 12px 14px;
  }
  .metric b {
    font-size: 25px;
  }
  #summary {
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    margin: 14px 0;
  }
  .layout {
    gap: 12px;
  }
  aside {
    display: block;
  }
  aside .card + h2 {
    margin-top: 10px !important;
  }
  #services .row {
    grid-template-columns: 1fr auto;
    gap: 5px 10px;
  }
  .row > span:nth-child(4) {
    text-align: right;
  }
  .row > span:nth-child(n + 3) {
    font-size: 12px;
    color: var(--soft);
  }
  .row > span:nth-child(3):before {
    content: "Antwortzeit ";
  }
  .row > span:nth-child(4):before {
    content: "Prüfung ";
  }
  .row {
    padding: 13px;
  }
  .fields {
    grid-template-columns: 1fr;
  }
  dialog {
    --inset: 16px;
  }
  dialog .bar {
    padding-block: 8px;
  }
  .wrap {
    width: 92%;
  }
  .bar {
    gap: 5px;
  }
  .actions button {
    flex: 1 1 auto;
  }
  #toast:not(:empty) {
    width: 92%;
  }
}
</style>
    <header>
      <div class="wrap bar">
        <div class="brand">
          <ha-menu-button></ha-menu-button>
          <svg viewBox="0 0 42 42" width="38" height="38" aria-hidden="true">
            <rect width="42" height="42" rx="12" fill="#087568" />
            <path
              d="M5 22h8l5-12 6 22 5-13 3 3h5"
              fill="none"
              stroke="#fff"
              stroke-width="2.7"
              stroke-linejoin="round"
            /></svg
          >ServerPulse <span>SchmittIT</span>
        </div>
        <button id="prefs">${tr("Einstellungen", "Settings")}</button>
      </div>
    </header>
    <main class="wrap">
      <div class="heading">
        <div>
          <p class="label" id="stamp">${tr("Daten werden geladen", "Loading data")}</p>
          <h1>${tr("Dienstüberwachung", "Service monitoring")}</h1>
        </div>
        <button class="primary" id="add">${tr("＋ Ziel anlegen", "＋ Add target")}</button>
      </div>
      <div id="issues" aria-live="polite"></div>
      <div id="incidents"></div>
      <div id="summary" role="group" aria-label="${tr("Dienste nach Status filtern", "Filter services by status")}"></div>
      <div class="layout">
        <section>
          <div class="title">
            <h2>${tr("Dienste", "Services")}</h2>
            <select id="filter" aria-label="${tr("Gruppe filtern", "Filter by group")}"></select>
          </div>
          <div class="card" id="services"></div>
        </section>
        <aside>
          <h2>${tr("Messstandort", "Monitoring site")}</h2>
          <div class="card" id="references"></div>
          <h2>${tr("Benachrichtigungen", "Notifications")}</h2>
          <div class="card" id="alerts"></div>
        </aside>
      </div>
    </main>
    <dialog id="modal" aria-labelledby="modalTitle">
      <div class="bar">
        <h2 id="modalTitle"></h2>
        <button id="close" aria-label="${tr("Schließen", "Close")}">✕</button>
      </div>
      <div id="modalBody">
        <div id="content"></div>
        <p role="alert" id="error"></p>
      </div>
    </dialog>
    <div id="toast" role="status"></div>
  `;
    ("use strict");
    const $ = (id) => root.getElementById(id);
    let data, timer;
    const esc = (v) =>
      String(v ?? "").replace(
        /[&<>"']/g,
        (c) =>
          ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;",
          })[c],
      );
    const when = (ts, short = false) =>
      ts
        ? new Date(ts * 1000).toLocaleString(locale, {
            timeZone: data.zone,
            ...(short
              ? { hour: "2-digit", minute: "2-digit", second: "2-digit" }
              : { dateStyle: "short", timeStyle: "medium" }),
          })
        : "–";
    const delay = (ms) => (ms == null ? "–" : ms + " ms");
    const pair = (n, v) =>
      '<div class="pair"><span>' +
      esc(n) +
      "</span><b>" +
      esc(v ?? "–") +
      "</b></div>";
    const opt = (v, n, sel) =>
      '<option value="' +
      esc(v) +
      '" ' +
      (sel === v ? "selected" : "") +
      ">" +
      esc(n) +
      "</option>";
    const phone = (s) =>
      s
        ? s
            .replace(/^mobile_app_/, "")
            .replaceAll("_", " ")
            .toUpperCase()
        : tr("Push deaktiviert", "Notifications off");
    const devices = (s) => (Array.isArray(s) ? s : s ? [s] : []);
    const names = (s) => devices(s).map(phone).join(", ") || tr("Push deaktiviert", "Notifications off");
    function picker(title, value) {
      const selected = devices(value);
      const choices = [...new Set([...data.receivers, ...selected])];
      return (
        '<fieldset class="wide devices"><legend>' +
        esc(title) +
        '</legend><div class="device-list">' +
        choices
          .map(
            (r) =>
              '<label><input type="checkbox" name="receiver" value="' +
              esc(r) +
              '"' +
              (selected.includes(r) ? " checked" : "") +
              ">" +
              esc(phone(r)) +
              (data.receivers.includes(r) ? "" : tr(" · fehlt", " · missing")) +
              "</label>",
          )
          .join("") +
        '</div><p class="hint">' +
        (choices.length
          ? tr("Mehrfachauswahl möglich. Ohne Auswahl bleibt Push aus.", "Select one or more devices. Leave empty to turn off notifications.")
          : tr("Keine Mobilgeräte für Push eingerichtet.", "No mobile devices configured for notifications.")) +
        "</p></fieldset>"
      );
    }
    const notice = (s, k = "warn") =>
      '<div class="notice ' + k + '">' + esc(s) + "</div>";
    function toast(s) {
      clearTimeout(timer);
      $("toast").textContent = s;
      timer = setTimeout(() => ($("toast").textContent = ""), 5000);
    }
    async function call(path, d) {
      const [action, id] = path.split("/");
      try {
        return await host.hass.callWS({
          type: "serverpulse/manage",
          action,
          data: d || (id ? { id } : {}),
        });
      } catch (e) {
        throw Error(msg(e.message) || tr("Home Assistant ist nicht erreichbar.", "Home Assistant is unreachable."));
      }
    }
    const firstCheck = (t) =>
      t.enabled &&
      !t.last &&
      t.status === "Unbekannt" &&
      (!t.next || data.now <= t.next - t.interval + t.timeout + 2);
    const statusText = (t) => (firstCheck(t) ? "Erste Prüfung" : t.status);
    const tone = (s) =>
      ({
        "Erste Prüfung": "checking",
        Verfügbar: "good",
        Störung: "bad",
        Verdacht: "warn",
        "Standort unklar": "warn",
        Wartung: "warn",
      })[s] || "";
    function row(t, ref = false) {
      const r = t.result;
      return (
        '<button class="row" data-id="' +
        esc(t.id) +
        '"><span><b>' +
        esc(t.name) +
        "</b><small>" +
        esc([t.group, new URL(t.url).host, r.ip].filter(Boolean).join(" · ")) +
        '</small></span><span class="badge ' +
        tone(statusText(t)) +
        '">' +
        esc(msg(statusText(t))) +
        "</span>" +
        (ref
          ? ""
          : "<span>" +
            delay(r.ms) +
            "</span><span>" +
            when(t.last, true) +
            "</span>") +
        "</button>"
      );
    }
    let activeFilter = "all";
    const filters = {
      all: [tr("Dienste", "Services"), () => true],
      available: ["Verfügbar", (t) => t.status === "Verfügbar"],
      incidents: [tr("Offene Vorfälle", "Open incidents"), (t) => !!t.alarm],
      paused: ["Pausiert", (t) => !t.enabled],
    };
    const buttons = new Map();
    for (const [key, [label]] of Object.entries(filters)) {
      const button = document.createElement("button");
      button.className = "card metric";
      button.setAttribute("aria-controls", "services");
      button.innerHTML = "<span>" + msg(label) + "</span> <b></b>";
      button.onclick = () => {
        activeFilter = activeFilter === key ? "all" : key;
        renderServices();
      };
      buttons.set(key, button);
      $("summary").append(button);
    }
    function priority(t) {
      if (t.alarm) return 2;
      return t.status === "Verdacht" ? 1 : 0;
    }
    function renderServices() {
      if (!data) return;
      const group = $("filter").value;
      const services = data.targets.filter(
        (t) => t.kind !== "reference" && (!group || t.group === group),
      );
      let visible;
      for (const [key, button] of buttons) {
        const matches = services.filter(filters[key][1]);
        const selected = key === activeFilter;
        if (selected) visible = matches;
        const site = key === "incidents" && data.site ? 1 : 0;
        button.querySelector("b").textContent = matches.length + site;
        button.setAttribute("aria-pressed", String(selected));
      }
      let empty = tr("Keine Dienste für diesen Filter.", "No services match this filter.");
      if (!services.length) empty = tr("Keine Dienste eingerichtet.", "No services configured.");
      if (activeFilter === "incidents")
        empty = data.site
          ? tr("Vorfall am Messstandort. Keine offenen Dienstvorfälle in dieser Auswahl.", "Monitoring site incident. No open service incidents in this selection.")
          : tr("Keine offenen Vorfälle in dieser Auswahl.", "No open incidents in this selection.");
      $("services").innerHTML =
        `<div class="cols"><span>${tr("Dienst", "Service")}</span><span>${tr("Zustand", "Status")}</span><span>${tr("Antwortzeit", "Response time")}</span><span>${tr("Letzte Prüfung", "Last check")}</span></div>` +
        (visible
          .sort((a, b) => priority(b) - priority(a))
          .map((t) => row(t))
          .join("") || '<p class="empty">' + empty + "</p>");
    }
    function render() {
      const ts = data.targets,
        services = ts.filter((t) => t.kind !== "reference"),
        refs = ts.filter((t) => t.kind === "reference");
      const issues = data.health.map(msg);
      if (!data.ready) issues.push(tr("Home Assistant ist noch nicht verbunden.", "Home Assistant is not connected yet."));
      const missing = [
        ...new Set(
          [data.settings.receiver, ...services.map((t) => t.receiver)]
            .flatMap(devices)
            .filter((r) => r && !data.receivers.includes(r)),
        ),
      ];
      if (missing.length)
        issues.push(tr("Empfänger fehlt · ", "Missing recipient · ") + missing.map(phone).join(", "));
      $("stamp").textContent =
        tr("Stand ", "Updated ") + when(data.now) + " · " + data.zone + " · v0.2.0-beta.12";
      $("issues").innerHTML = issues.map((x) => notice(x)).join("");
      const alarms = services.filter((t) => t.alarm);
      $("incidents").innerHTML =
        (data.site
          ? notice(
              tr("Verbindung am Messstandort unklar seit ", "Monitoring site connectivity uncertain since ") + when(data.site),
              "bad",
            )
          : "") +
        alarms
          .map((t) =>
            notice(
              t.name +
                tr(" · seit ", " · since ") +
                when(t.alarm) +
                " · " +
                msg(t.result.error || t.status),
              "bad",
            ),
          )
          .join("") +
        services
          .filter((t) => t.enabled && t.warning)
          .map((t) =>
            notice(
              t.name +
                tr(" · Zertifikat prüfen · ", " · Check certificate · ") +
                (t.result.days ?? "–") +
                tr(" Tage Restlaufzeit", " days remaining"),
            ),
          )
          .join("");
      const g = $("filter").value;
      $("filter").innerHTML =
        opt("", tr("Alle Gruppen", "All groups"), g) +
        [...new Set(services.map((t) => t.group).filter(Boolean))]
          .map((x) => opt(x, x, g))
          .join("");
      renderServices();
      $("references").innerHTML =
        '<p class="hint">' +
        (data.complete
          ? tr("Zwei aktive Referenzen", "Two active references")
          : tr("Erkennung eingeschränkt. Zwei aktive Referenzen mit aktuellen Messwerten erforderlich.", "Detection limited. Two active references with recent results are required.")) +
        "</p>" +
        refs.map((t) => row(t, true)).join("");
      $("alerts").innerHTML =
        "<h3>" +
        esc(names(data.settings.receiver)) +
        `</h3><p class="hint">${tr("Standortmeldungen · ", "Site alerts · ")}` +
        data.pending.length +
        tr(" ausstehend</p>", " pending</p>") +
        data.pending
          .map((p) =>
            notice(
              p.title.replace(/^[^·]+?(?= · |$)/, msg) +
                " · " +
                phone(p.receiver) +
                " · " +
                p.tries +
                tr(" Versuche", " attempts"),
            ),
          )
          .join("") +
        `<button id="push">${tr("Testnachricht senden", "Send test notification")}</button>`;
      $("push").onclick = async (event) => {
        const selected = devices(data.settings.receiver);
        const button = event.currentTarget;
        if (
          selected.length &&
          confirm(tr("Testnachricht an ", "Send a test notification to ") + names(selected) + tr(" senden?", "?"))
        ) {
          button.disabled = true;
          try {
            const { failed } = await call("push", { receiver: selected });
            toast(
              failed.length
                ? tr("Übergabe fehlgeschlagen für ", "Delivery request failed for ") + names(failed)
                : tr("An Home Assistant übergeben für ", "Sent to Home Assistant for ") + names(selected),
            );
          } catch (e) {
            toast(e.message);
          } finally {
            button.disabled = false;
          }
        } else if (!selected.length) prefs();
      };
    }
    let revision = 0,
      poll,
      stopped = false,
      deferred = false,
      revealId;
    async function refresh(changedId) {
      if (stopped) return;
      if (changedId) revealId = changedId;
      deferred = false;
      clearTimeout(poll);
      const request = ++revision;
      let delayMs = 15000;
      try {
        const fresh = await call("state");
        if (stopped || revision !== request) return;
        data = fresh;
        const changed = data.targets.find((t) => t.id === revealId);
        revealId = undefined;
        if (changed && changed.kind !== "reference") {
          // Don't hide the edited service behind a filter it just stopped matching.
          if (!filters[activeFilter][1](changed)) activeFilter = "all";
          if ($("filter").value && $("filter").value !== changed.group)
            $("filter").value = "";
        }
        render();
        if (data.targets.some(firstCheck)) delayMs = 1000;
        const waiting = $("content").querySelector("[data-first-check]");
        if (waiting && $("modal").open) {
          const current = data.targets.find(
            (t) => t.id === waiting.dataset.firstCheck,
          );
          if (current && !firstCheck(current)) await detail(current, waiting);
        }
      } catch (e) {
        if (stopped || revision !== request) return;
        $("issues").innerHTML = notice(
          tr("Keine aktuellen Daten. ", "No current data. ") + e.message,
          "bad",
        );
      } finally {
        if (!stopped && revision === request)
          poll = setTimeout(() => {
            poll = undefined;
            pollIfVisible();
          }, delayMs);
      }
    }
    function pollIfVisible() {
      if (stopped) return;
      deferred =
        document.hidden ||
        ($("modal").open && !$("content").querySelector("[data-first-check]"));
      if (!deferred) refresh();
    }
    function modal(title, body) {
      $("modalTitle").textContent = title;
      $("error").textContent = "";
      $("content").innerHTML = body;
      if (!$("modal").open) $("modal").showModal();
      $("modalBody").scrollTop = 0;
    }
    function field(key, title, value, type = "text", wide = false) {
      return (
        '<label class="' +
        (wide ? "wide" : "") +
        '">' +
        esc(title) +
        '<input type="' +
        type +
        '" name="' +
        key +
        '" value="' +
        esc(value) +
        '" ' +
        (type === "number" || type === "datetime-local" ? "required" : "") +
        "></label>"
      );
    }
    function form(title, body, action, id) {
      modal(
        title,
        '<form><div class="fields">' +
          body +
          `</div><div class="actions"><button class="primary">${tr("Speichern", "Save")}</button></div></form>`,
      );
      const f = $("content").querySelector("form");
      const devicePicker = f.querySelector(".devices");
      const kind = f.querySelector('[name="kind"]');
      if (kind) {
        kind.onchange = () => {
          devicePicker.hidden = kind.value === "reference";
          $("siteHint").hidden = !devicePicker.hidden;
        };
        kind.onchange();
      }
      f.onsubmit = async (ev) => {
        ev.preventDefault();
        const submit = f.querySelector("button.primary");
        if (submit.disabled) return;
        submit.disabled = true;
        submit.textContent = tr("Speichert …", "Saving …");
        $("error").textContent = "";
        try {
          const d = id ? { id } : {};
          if (devicePicker) d.receiver = [];
          if (action === "settings") {
            d.limit_mb =
              $("limitChoice").value === "custom"
                ? $("limitValue").valueAsNumber
                : Number($("limitChoice").value);
            const pageBytes = data.storage?.page_bytes;
            if (
              pageBytes &&
              d.limit_mb < data.settings.limit_mb &&
              data.storage.file_bytes / pageBytes >=
                Math.floor(
                  Math.floor((d.limit_mb * 1000000) / pageBytes) * 0.95,
                )
            ) {
              if (
                !confirm(
                  tr("Datenbank verkleinern? Die ältesten Messwerte können dauerhaft gelöscht werden. Vorfälle bleiben erhalten.", "Reduce database size? This may permanently delete the oldest samples. Incidents will be retained."),
                )
              )
                return;
              d.confirm_trim = true;
            }
          }
          // Home Assistant's shadow DOM form.elements iterator throws.
          for (const el of f.querySelectorAll("input[name], select[name]")) {
            if (el.name === "receiver") {
              if (!devicePicker.hidden && el.checked) d.receiver.push(el.value);
              continue;
            }
            d[el.name] =
              el.type === "number"
                ? el.valueAsNumber
                : el.type === "checkbox"
                  ? el.checked
                  : el.value;
          }
          if (
            d.apply_all &&
            !confirm(
              tr("Empfänger für alle bestehenden Dienste ersetzen?\n", "Replace recipients for all existing services?\n") +
                names(d.receiver),
            )
          )
            return;
          const previous = id && data.targets.find((t) => t.id === id);
          if (action === "save" && previous &&
              (previous.url !== d.url || previous.kind !== d.kind) &&
              !confirm(tr("Neue Messreihe beginnen? Die Verfügbarkeit wird neu berechnet. Frühere Messungen und Wartungen bleiben erhalten.", "Start a new series? Availability will be recalculated. Earlier samples and maintenance windows will be kept.")))
            return;
          const saved = await call(action, d);
          if (f.isConnected) $("modal").close();
          await refresh(action === "save" ? saved.id : undefined);
          toast(
            action === "save" && d.enabled
              ? tr("Gespeichert. Überwachung aktiv.", "Saved. Monitoring is active.")
              : tr("Gespeichert.", "Saved."),
          );
        } catch (e) {
          if (f.isConnected) {
            $("error").textContent = e.message || tr("Speichern fehlgeschlagen.", "Unable to save.");
            $("error").scrollIntoView({ block: "nearest" });
          }
        } finally {
          submit.disabled = false;
          submit.textContent = tr("Speichern", "Save");
        }
      };
    }
    function edit(
      t = {
        name: "",
        kind: "web",
        url: "https://",
        code: 200,
        timeout: 10,
        interval: 60,
        receiver: data.settings.receiver,
      },
    ) {
      form(
        t.id ? tr("Ziel bearbeiten", "Edit target") : tr("Ziel anlegen", "Add target"),
        field("name", "Name", t.name) +
          `<label>${tr("Prüfprofil", "Check profile")}<select name="kind">` +
          Object.entries({
            web: "Website",
            panel: "Plesk",
            nextcloud: "Nextcloud",
            reference: tr("Referenz", "Reference"),
          })
            .map(([v, n]) => opt(v, n, t.kind))
            .join("") +
          "</select></label>" +
          field("url", tr("Vollständige URL ohne Parameter", "Full URL without parameters"), t.url, "url", true) +
          field("code", tr("HTTP-Status", "HTTP status"), t.code, "number") +
          field("marker", tr("Textmerkmal", "Required text"), t.marker) +
          field("interval", tr("Intervall in Sekunden", "Interval in seconds"), t.interval, "number") +
          field("timeout", tr("Zeitlimit in Sekunden", "Timeout in seconds"), t.timeout, "number") +
          field("group", tr("Gruppe (optional)", "Group (optional)"), t.group, "text", true) +
          picker(tr("Push-Empfänger", "Notification recipients"), t.receiver) +
          `<p class="hint wide" id="siteHint" hidden>${tr("Referenzen verwenden die Empfänger für Standortmeldungen.", "References use the recipients configured for site alerts.")}</p>` +
          '<label class="wide"><input name="enabled" type="checkbox" ' +
          (t.enabled ? "checked" : "") +
          `>${tr("Prüfungen aktivieren", "Enable checks")}</label><p class="hint wide">${tr("Nur bestätigte Zuordnungen gruppieren. Weiterleitungen werden abgelehnt.", "Only group confirmed targets. Redirects are blocked.")}</p>`,
        "save",
        t.id,
      );
    }
    function prefs() {
      const s = data.settings;
      const limit = s.limit_mb ?? 160;
      const sizes = [8, 16, 32, 50, 64, 100, 128, 160, 256, 512, 1024];
      const choice = sizes.includes(limit) ? limit : "custom";
      const mb = (bytes) =>
        (bytes / 1000000).toLocaleString(locale, { maximumFractionDigits: 2 });
      form(
        tr("Einstellungen", "Settings"),
        picker(tr("Standortmeldungen und neue Ziele", "Site alerts and new targets"), s.receiver) +
          `<label class="wide"><input type="checkbox" name="apply_all">${tr("Empfänger auch für alle bestehenden Dienste ersetzen", "Also replace recipients for all existing services")}</label>` +
          Object.entries({
            confirm: tr("Fehler bis Alarm", "Failures before alert"),
            stale: tr("Intervalle bis unbekannt", "Intervals until unknown"),
            remind: tr("Erinnerung in Std. (0 = aus)", "Reminder in hours (0 = off)"),
            warn: tr("TLS-Warnung unter Tagen", "TLS warning below (days)"),
            urgent: tr("Dringend unter Tagen", "Urgent below (days)"),
            retention: tr("Messwerte in Tagen", "Keep samples (days)"),
            incidents: tr("Vorfälle in Tagen", "Keep incidents (days)"),
          })
            .map(([k, n]) => field(k, n, s[k], "number"))
            .join("") +
          '<div class="wide storage">' +
          (data.storage
            ? pair(
                tr("ServerPulse-Datenbank", "ServerPulse database"),
                mb(data.storage.file_bytes) + tr(" von ", " of ") + limit + " MB",
              ) +
              `<progress aria-label="${tr("Belegter Speicher", "Storage used")}" max="` +
              data.storage.limit_bytes +
              '" value="' +
              data.storage.used_bytes +
              '"></progress>' +
              '<p class="hint">' +
              mb(data.storage.used_bytes) +
              tr(" MB mit Daten belegt. Freie Seiten werden wiederverwendet.</p>", " MB used. Free pages will be reused.</p>") +
              pair(tr("Älteste Messung", "Oldest sample"), when(data.storage.oldest)) +
              (data.storage.capacity_days == null ? "" :
                pair(tr("Geschätzte Reichweite", "Estimated coverage"), tr("ca. ", "approx. ") + data.storage.capacity_days.toLocaleString(locale) + tr(" Tage", " days")) +
                (data.storage.capacity_days < s.retention
                  ? notice(tr("Das Speicherlimit kann die gewählte Aufbewahrungsdauer verkürzen.", "The storage limit may shorten the selected retention period."))
                  : ""))
            : "") +
          `</div><label>${tr("Speicherlimit", "Storage limit")}<select id="limitChoice">` +
          sizes.map((n) => opt(n, n + " MB", choice)).join("") +
          opt("custom", tr("Eigener Wert …", "Custom size …"), choice) +
          `</select></label><label id="customLimit">${tr("Eigener Wert (8–4096 MB)", "Custom size (8–4096 MB)")}` +
          '<input id="limitValue" type="number" min="8" max="4096" required value="' +
          limit +
          '"></label>' +
          `<p class="wide hint">${tr("Bei 95 % Belegung entfernt ServerPulse die ältesten Messwerte. Das Limit gilt nur für die ServerPulse-Datenbank. Vorfälle behalten ihre eigene Aufbewahrungsfrist.", "At 95% capacity ServerPulse removes the oldest samples. This limit applies only to the ServerPulse database. Incidents have their own retention period.")}</p>`,
        "settings",
      );
      $("limitChoice").onchange = () => {
        const custom = $("limitChoice").value === "custom";
        $("customLimit").hidden = !custom;
        $("limitValue").disabled = !custom;
      };
      $("limitChoice").onchange();
    }
    function maintenance(t) {
      form(
        tr("Wartung · ", "Maintenance · ") + t.name,
        `<p class="wide hint">${tr("Zeitzone ", "Time zone ")}` +
          esc(data.zone) +
          "</p>" +
          field("start", tr("Beginn", "Start"), "", "datetime-local") +
          field("end", tr("Ende", "End"), "", "datetime-local") +
          (t.group
            ? `<label class="wide"><input type="checkbox" name="group">${tr("Für gesamte Gruppe ", "For the entire group ")}` +
              esc(t.group) +
              "</label>"
            : ""),
        "maintenance",
        t.id,
      );
    }
    async function detail(t, waiting) {
      try {
        const h = await call("history/" + t.id);
        if (stopped || (waiting && (!waiting.isConnected || !$("modal").open)))
          return;
        t = data.targets.find((current) => current.id === t.id);
        if (!t) return;
        const r = t.result;
        const scroll = waiting ? $("modalBody").scrollTop : 0;
        modal(
          t.name,
          pair("Status", msg(statusText(t))) +
            pair(tr("Adresse", "Address"), t.url) +
            pair(tr("Ziel-IP", "Target IP"), r.ip) +
            pair("HTTP", r.code) +
            pair(tr("Antwortzeit", "Response time"), delay(r.ms)) +
            pair(tr("Letzte Prüfung", "Last check"), when(t.last)) +
            pair(tr("Letzter Erfolg", "Last success"), when(t.success)) +
            pair(tr("Zertifikat", "Certificate"), r.days == null ? "–" : r.days + tr(" Tage", " days")) +
            pair(tr("Fehler", "Error"), msg(r.error) || "–") +
            pair(
              tr("Empfänger", "Recipients"),
              t.kind === "reference"
                ? names(data.settings.receiver)
                : names(t.receiver),
            ) +
            `<div class="actions"><button id="edit">${tr("Bearbeiten", "Edit")}</button><button id="toggle" class="primary">` +
            (t.enabled ? tr("Pausieren", "Pause") : tr("Aktivieren", "Enable")) +
            "</button>" +
            (t.enabled ? `<button id="test">${tr("Jetzt testen", "Test now")}</button>` : "") +
            `<button id="maint">${tr("Wartung", "Maintenance")}</button><button class="danger" id="delete">${tr("Löschen", "Delete")}</button></div><div id="result"></div>` +
            t.maintenance
              .map(([a, b]) => pair(tr("Wartung", "Maintenance"), when(a) + " – " + when(b)))
              .join("") +
            `<h3>${tr("Verfügbarkeit", "Availability")}</h3>` +
            (t.changed_at ? pair(tr("Aktuelle Messreihe seit", "Current series since"), when(t.changed_at)) : "") +
            pair(
              tr("Gültige Messungen", "Valid samples"),
              h.availability == null
                ? tr("Keine Daten", "No data")
                : h.availability.toLocaleString(locale) + " %",
            ) +
            Object.entries(h.counts)
              .map(([k, n]) => pair(msg(k), n))
              .join("") +
            `<h3>${tr("Vorfälle", "Incidents")}</h3><div class="history">` +
            (h.incidents
              .map((i) =>
                pair(
                  when(i.start),
                  msg(i.reason) +
                    " · " +
                    (i.end ? tr("beendet", "resolved") : tr("offen", "open")) +
                    " · " +
                    (i.gap ? tr("ca. ", "approx. ") : "") +
                    Math.round(((i.end || data.now) - i.start) / 60) +
                    tr(" Min.", " min"),
                ),
              )
              .join("") || tr("Keine Vorfälle", "No incidents")) +
            `</div><h3>${tr("Letzte Messungen", "Recent samples")}</h3><div class="history">` +
            (h.samples
              .map((s) =>
                pair(
                  when(s.ts),
                  [s.previous ? tr("Frühere Messreihe", "Previous series") : "", msg(s.category), msg(s.error), delay(s.ms)]
                    .filter(Boolean)
                    .join(" · "),
                ),
              )
              .join("") || tr("Keine Daten", "No data")) +
            "</div>",
        );
        if (firstCheck(t)) {
          $("toggle").dataset.firstCheck = t.id;
          if ($("test")) $("test").disabled = true;
        }
        $("modalBody").scrollTop = scroll;
        $("edit").onclick = () => edit(t);
        $("maint").onclick = () => maintenance(t);
        for (const a of ["toggle", "delete", "test"])
          if ($(a))
            $(a).onclick = async () => {
              const button = $(a);
              if (button.disabled) return;
              if (
                a === "delete" &&
                !confirm(tr("Ziel und Verlauf unwiderruflich löschen?", "Permanently delete the target and its history?"))
              )
                return;
              if (
                a === "toggle" &&
                !t.enabled &&
                !confirm(tr("Regelmäßige Prüfungen für ", "Start scheduled checks for ") + t.name + tr(" starten?", "?"))
              )
                return;
              button.disabled = true;
              try {
                const v = await call(a, { id: t.id });
                if (a === "test")
                  $("result").innerHTML = notice(
                    [msg(v.error) || tr("Erfolgreich", "Success"), v.code, v.ip, delay(v.ms)]
                      .filter(Boolean)
                      .join(" · "),
                    v.error ? "bad" : "good",
                  );
                else {
                  $("modal").close();
                  await refresh(a === "toggle" ? t.id : undefined);
                  if (a === "toggle")
                    toast(
                      t.enabled
                        ? tr("Überwachung pausiert.", "Monitoring paused.")
                        : tr("Überwachung aktiv.", "Monitoring enabled."),
                    );
                }
              } catch (e) {
                $("error").textContent = e.message;
              } finally {
                button.disabled = false;
              }
            };
      } catch (e) {
        toast(e.message);
      }
    }
    $("close").onclick = () => $("modal").close();
    $("prefs").onclick = () => data && prefs();
    $("add").onclick = () => data && edit();
    $("filter").onchange = renderServices;
    const selectRow = (ev) => {
      const el = ev.target.closest("[data-id]");
      if (el) detail(data.targets.find((t) => t.id === el.dataset.id));
    };
    const onClose = () => {
      if (deferred) pollIfVisible();
    };
    root.addEventListener("click", selectRow);
    document.addEventListener("visibilitychange", pollIfVisible);
    $("modal").addEventListener("close", onClose);
    host.cleanup = () => {
      stopped = true;
      clearTimeout(timer);
      clearTimeout(poll);
      document.removeEventListener("visibilitychange", pollIfVisible);
      root.removeEventListener("click", selectRow);
      $("modal").removeEventListener("close", onClose);
    };
    refresh();
  }
}
if (!customElements.get("serverpulse-panel"))
  customElements.define("serverpulse-panel", ServerPulsePanel);
