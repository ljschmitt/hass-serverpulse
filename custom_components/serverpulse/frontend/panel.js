class ServerPulsePanel extends HTMLElement {
  set hass(value) {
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
        <button id="prefs">Einstellungen</button>
      </div>
    </header>
    <main class="wrap">
      <div class="heading">
        <div>
          <p class="label" id="stamp">Daten werden geladen</p>
          <h1>Dienstüberwachung</h1>
        </div>
        <button class="primary" id="add">＋ Ziel anlegen</button>
      </div>
      <div id="issues" aria-live="polite"></div>
      <div id="incidents"></div>
      <div id="summary" role="group" aria-label="Dienste nach Status filtern"></div>
      <div class="layout">
        <section>
          <div class="title">
            <h2>Dienste</h2>
            <select id="filter" aria-label="Gruppe filtern"></select>
          </div>
          <div class="card" id="services"></div>
        </section>
        <aside>
          <h2>Messstandort</h2>
          <div class="card" id="references"></div>
          <h2>Benachrichtigungen</h2>
          <div class="card" id="alerts"></div>
        </aside>
      </div>
    </main>
    <dialog id="modal" aria-labelledby="modalTitle">
      <div class="bar">
        <h2 id="modalTitle"></h2>
        <button id="close" aria-label="Schließen">✕</button>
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
        ? new Date(ts * 1000).toLocaleString("de-DE", {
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
        : "Push deaktiviert";
    const devices = (s) => (Array.isArray(s) ? s : s ? [s] : []);
    const names = (s) => devices(s).map(phone).join(", ") || "Push deaktiviert";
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
              (data.receivers.includes(r) ? "" : " · fehlt") +
              "</label>",
          )
          .join("") +
        '</div><p class="hint">' +
        (choices.length
          ? "Mehrfachauswahl möglich. Ohne Auswahl bleibt Push aus."
          : "Keine Mobilgeräte für Push eingerichtet.") +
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
        throw Error(e.message || "Home Assistant ist nicht erreichbar.");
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
        esc(statusText(t)) +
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
      all: ["Dienste", () => true],
      available: ["Verfügbar", (t) => t.status === "Verfügbar"],
      incidents: ["Offene Vorfälle", (t) => !!t.alarm],
      paused: ["Pausiert", (t) => !t.enabled],
    };
    const buttons = new Map();
    for (const [key, [label]] of Object.entries(filters)) {
      const button = document.createElement("button");
      button.className = "card metric";
      button.setAttribute("aria-controls", "services");
      button.innerHTML = "<span>" + label + "</span> <b></b>";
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
      let empty = "Keine Dienste für diesen Filter.";
      if (!services.length) empty = "Keine Dienste eingerichtet.";
      if (activeFilter === "incidents")
        empty = data.site
          ? "Vorfall am Messstandort. Keine offenen Dienstvorfälle in dieser Auswahl."
          : "Keine offenen Vorfälle in dieser Auswahl.";
      $("services").innerHTML =
        '<div class="cols"><span>Dienst</span><span>Zustand</span><span>Antwortzeit</span><span>Letzte Prüfung</span></div>' +
        (visible
          .sort((a, b) => priority(b) - priority(a))
          .map((t) => row(t))
          .join("") || '<p class="empty">' + empty + "</p>");
    }
    function render() {
      const ts = data.targets,
        services = ts.filter((t) => t.kind !== "reference"),
        refs = ts.filter((t) => t.kind === "reference");
      const issues = [...data.health];
      if (!data.ready) issues.push("Home Assistant ist noch nicht verbunden.");
      const missing = [
        ...new Set(
          [data.settings.receiver, ...services.map((t) => t.receiver)]
            .flatMap(devices)
            .filter((r) => r && !data.receivers.includes(r)),
        ),
      ];
      if (missing.length)
        issues.push("Empfänger fehlt · " + missing.map(phone).join(", "));
      $("stamp").textContent =
        "Stand " + when(data.now) + " · " + data.zone + " · v0.2.0-beta.11";
      $("issues").innerHTML = issues.map((x) => notice(x)).join("");
      const alarms = services.filter((t) => t.alarm);
      $("incidents").innerHTML =
        (data.site
          ? notice(
              "Verbindung am Messstandort unklar seit " + when(data.site),
              "bad",
            )
          : "") +
        alarms
          .map((t) =>
            notice(
              t.name +
                " · seit " +
                when(t.alarm) +
                " · " +
                (t.result.error || t.status),
              "bad",
            ),
          )
          .join("") +
        services
          .filter((t) => t.enabled && t.warning)
          .map((t) =>
            notice(
              t.name +
                " · Zertifikat prüfen · " +
                (t.result.days ?? "–") +
                " Tage Restlaufzeit",
            ),
          )
          .join("");
      const g = $("filter").value;
      $("filter").innerHTML =
        opt("", "Alle Gruppen", g) +
        [...new Set(services.map((t) => t.group).filter(Boolean))]
          .map((x) => opt(x, x, g))
          .join("");
      renderServices();
      $("references").innerHTML =
        '<p class="hint">' +
        (data.complete
          ? "Zwei aktive Referenzen"
          : "Erkennung eingeschränkt. Zwei aktive Referenzen mit aktuellen Messwerten erforderlich.") +
        "</p>" +
        refs.map((t) => row(t, true)).join("");
      $("alerts").innerHTML =
        "<h3>" +
        esc(names(data.settings.receiver)) +
        '</h3><p class="hint">Standortmeldungen · ' +
        data.pending.length +
        " ausstehend</p>" +
        data.pending
          .map((p) =>
            notice(
              p.title +
                " · " +
                phone(p.receiver) +
                " · " +
                p.tries +
                " Versuche",
            ),
          )
          .join("") +
        '<button id="push">Testnachricht senden</button>';
      $("push").onclick = async (event) => {
        const selected = devices(data.settings.receiver);
        const button = event.currentTarget;
        if (
          selected.length &&
          confirm("Testnachricht an " + names(selected) + " senden?")
        ) {
          button.disabled = true;
          try {
            const { failed } = await call("push", { receiver: selected });
            toast(
              failed.length
                ? "Übergabe fehlgeschlagen für " + names(failed)
                : "An Home Assistant übergeben für " + names(selected),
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
          "Keine aktuellen Daten. " + e.message,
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
          '</div><div class="actions"><button class="primary">Speichern</button></div></form>',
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
        submit.textContent = "Speichert …";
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
                  "Datenbank verkleinern? Die ältesten Messwerte können dauerhaft gelöscht werden. Vorfälle bleiben erhalten.",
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
              "Empfänger für alle bestehenden Dienste ersetzen?\n" +
                names(d.receiver),
            )
          )
            return;
          const previous = id && data.targets.find((t) => t.id === id);
          if (action === "save" && previous &&
              (previous.url !== d.url || previous.kind !== d.kind) &&
              !confirm("Neue Messreihe beginnen? Die Verfügbarkeit wird neu berechnet. Frühere Messungen und Wartungen bleiben erhalten."))
            return;
          const saved = await call(action, d);
          if (f.isConnected) $("modal").close();
          await refresh(action === "save" ? saved.id : undefined);
          toast(
            action === "save" && d.enabled
              ? "Gespeichert. Überwachung aktiv."
              : "Gespeichert.",
          );
        } catch (e) {
          if (f.isConnected) {
            $("error").textContent = e.message || "Speichern fehlgeschlagen.";
            $("error").scrollIntoView({ block: "nearest" });
          }
        } finally {
          submit.disabled = false;
          submit.textContent = "Speichern";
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
        t.id ? "Ziel bearbeiten" : "Ziel anlegen",
        field("name", "Name", t.name) +
          '<label>Prüfprofil<select name="kind">' +
          Object.entries({
            web: "Website",
            panel: "Plesk",
            nextcloud: "Nextcloud",
            reference: "Referenz",
          })
            .map(([v, n]) => opt(v, n, t.kind))
            .join("") +
          "</select></label>" +
          field("url", "Vollständige URL ohne Parameter", t.url, "url", true) +
          field("code", "HTTP-Status", t.code, "number") +
          field("marker", "Textmerkmal", t.marker) +
          field("interval", "Intervall in Sekunden", t.interval, "number") +
          field("timeout", "Zeitlimit in Sekunden", t.timeout, "number") +
          field("group", "Gruppe (optional)", t.group, "text", true) +
          picker("Push-Empfänger", t.receiver) +
          '<p class="hint wide" id="siteHint" hidden>Referenzen verwenden die Empfänger für Standortmeldungen.</p>' +
          '<label class="wide"><input name="enabled" type="checkbox" ' +
          (t.enabled ? "checked" : "") +
          '>Prüfungen aktivieren</label><p class="hint wide">Nur bestätigte Zuordnungen gruppieren. Weiterleitungen werden abgelehnt.</p>',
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
        (bytes / 1000000).toLocaleString("de-DE", { maximumFractionDigits: 2 });
      form(
        "Einstellungen",
        picker("Standortmeldungen und neue Ziele", s.receiver) +
          '<label class="wide"><input type="checkbox" name="apply_all">Empfänger auch für alle bestehenden Dienste ersetzen</label>' +
          Object.entries({
            confirm: "Fehler bis Alarm",
            stale: "Intervalle bis unbekannt",
            remind: "Erinnerung in Std. (0 = aus)",
            warn: "TLS-Warnung unter Tagen",
            urgent: "Dringend unter Tagen",
            retention: "Messwerte in Tagen",
            incidents: "Vorfälle in Tagen",
          })
            .map(([k, n]) => field(k, n, s[k], "number"))
            .join("") +
          '<div class="wide storage">' +
          (data.storage
            ? pair(
                "ServerPulse-Datenbank",
                mb(data.storage.file_bytes) + " von " + limit + " MB",
              ) +
              '<progress aria-label="Belegter Speicher" max="' +
              data.storage.limit_bytes +
              '" value="' +
              data.storage.used_bytes +
              '"></progress>' +
              '<p class="hint">' +
              mb(data.storage.used_bytes) +
              " MB mit Daten belegt. Freie Seiten werden wiederverwendet.</p>" +
              pair("Älteste Messung", when(data.storage.oldest)) +
              (data.storage.capacity_days == null ? "" :
                pair("Geschätzte Reichweite", "ca. " + data.storage.capacity_days.toLocaleString("de-DE") + " Tage") +
                (data.storage.capacity_days < s.retention
                  ? notice("Das Speicherlimit kann die gewählte Aufbewahrungsdauer verkürzen.")
                  : ""))
            : "") +
          '</div><label>Speicherlimit<select id="limitChoice">' +
          sizes.map((n) => opt(n, n + " MB", choice)).join("") +
          opt("custom", "Eigener Wert …", choice) +
          '</select></label><label id="customLimit">Eigener Wert (8–4096 MB)' +
          '<input id="limitValue" type="number" min="8" max="4096" required value="' +
          limit +
          '"></label>' +
          '<p class="wide hint">Bei 95 % Belegung entfernt ServerPulse die ältesten Messwerte. Das Limit gilt nur für die ServerPulse-Datenbank. Vorfälle behalten ihre eigene Aufbewahrungsfrist.</p>',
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
        "Wartung · " + t.name,
        '<p class="wide hint">Zeitzone ' +
          esc(data.zone) +
          "</p>" +
          field("start", "Beginn", "", "datetime-local") +
          field("end", "Ende", "", "datetime-local") +
          (t.group
            ? '<label class="wide"><input type="checkbox" name="group">Für gesamte Gruppe ' +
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
          pair("Status", statusText(t)) +
            pair("Adresse", t.url) +
            pair("Ziel-IP", r.ip) +
            pair("HTTP", r.code) +
            pair("Antwortzeit", delay(r.ms)) +
            pair("Letzte Prüfung", when(t.last)) +
            pair("Letzter Erfolg", when(t.success)) +
            pair("Zertifikat", r.days == null ? "–" : r.days + " Tage") +
            pair("Fehler", r.error || "–") +
            pair(
              "Empfänger",
              t.kind === "reference"
                ? names(data.settings.receiver)
                : names(t.receiver),
            ) +
            '<div class="actions"><button id="edit">Bearbeiten</button><button id="toggle" class="primary">' +
            (t.enabled ? "Pausieren" : "Aktivieren") +
            "</button>" +
            (t.enabled ? '<button id="test">Jetzt testen</button>' : "") +
            '<button id="maint">Wartung</button><button class="danger" id="delete">Löschen</button></div><div id="result"></div>' +
            t.maintenance
              .map(([a, b]) => pair("Wartung", when(a) + " – " + when(b)))
              .join("") +
            "<h3>Verfügbarkeit</h3>" +
            (t.changed_at ? pair("Aktuelle Messreihe seit", when(t.changed_at)) : "") +
            pair(
              "Gültige Messungen",
              h.availability == null
                ? "Keine Daten"
                : h.availability.toLocaleString("de-DE") + " %",
            ) +
            Object.entries(h.counts)
              .map(([k, n]) => pair(k, n))
              .join("") +
            '<h3>Vorfälle</h3><div class="history">' +
            (h.incidents
              .map((i) =>
                pair(
                  when(i.start),
                  i.reason +
                    " · " +
                    (i.end ? "beendet" : "offen") +
                    " · " +
                    (i.gap ? "ca. " : "") +
                    Math.round(((i.end || data.now) - i.start) / 60) +
                    " Min.",
                ),
              )
              .join("") || "Keine Vorfälle") +
            '</div><h3>Letzte Messungen</h3><div class="history">' +
            (h.samples
              .map((s) =>
                pair(
                  when(s.ts),
                  [s.previous ? "Frühere Messreihe" : "", s.category, s.error, delay(s.ms)]
                    .filter(Boolean)
                    .join(" · "),
                ),
              )
              .join("") || "Keine Daten") +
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
                !confirm("Ziel und Verlauf unwiderruflich löschen?")
              )
                return;
              if (
                a === "toggle" &&
                !t.enabled &&
                !confirm("Regelmäßige Prüfungen für " + t.name + " starten?")
              )
                return;
              button.disabled = true;
              try {
                const v = await call(a, { id: t.id });
                if (a === "test")
                  $("result").innerHTML = notice(
                    [v.error || "Erfolgreich", v.code, v.ip, delay(v.ms)]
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
                        ? "Überwachung pausiert."
                        : "Überwachung aktiv.",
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
