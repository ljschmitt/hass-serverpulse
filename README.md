# ServerPulse

[English documentation](README.en.md) · [Sicherheitsproblem melden](SECURITY.md)

ServerPulse 1.0.2 unterstützt Home Assistant Core ab 2026.12.0. Die Integration überwacht von Home Assistant aus öffentliche HTTP- und HTTPS-Dienste, Plesk, Nextcloud und TLS-Zertifikate. Sie misst die Erreichbarkeit, keine Betriebssystemlaufzeit.

Panel und Dashboard-Karte folgen der Sprache des Home-Assistant-Profils. Bei deutscher Sprache erscheinen die Oberflächen auf Deutsch, sonst auf Englisch. Statuswerte für Automationen und Push-Nachrichten bleiben deutsch. Nach dem Update bei Bedarf die Ansicht neu laden.

![Beispiel mit einem simulierten Ausfall und zwei Referenzdiensten](docs/overview-de.png)

Die vier Kacheln über der Diensteliste sind Filter. Wähle **Verfügbar**, **Offene Vorfälle** oder **Pausiert**. Mit **Dienste** oder einem zweiten Klick auf die aktive Kachel siehst du wieder alle Dienste der gewählten Gruppe. Ein Vorfall am Messstandort zählt gruppenübergreifend und bleibt wie alle Warnungen sichtbar. Die Auswahl ändert nur die Ansicht und bleibt bei automatischen Aktualisierungen erhalten.

Die Liste zeigt zuerst bestätigte Störungen, direkt danach Dienste mit dem Status **Verdacht**. Nach einer erfolgreichen Prüfung rückt der Dienst wieder an seine ursprüngliche Position.

Nach dem Aktivieren zeigt das Panel **Erste Prüfung**. Es fragt den Stand der ersten Messung jede Sekunde bei Home Assistant ab. Das Ergebnis erscheint automatisch in der Liste und in den geöffneten Details. Danach gilt wieder der normale Aktualisierungstakt von 15 Sekunden. Würde der aktuelle Filter den gerade bearbeiteten Dienst ausblenden, hebt das Panel diesen Filter auf.

## Aufbau und Installation

Die Repository-Wurzel enthält `hacs.json`, `Version` und genau eine Integration unter `custom_components/serverpulse`. Das Panel und die Dashboard-Karte sind enthalten. Ein eigener Container, ein Broker oder ein Zugriffstoken sind nicht erforderlich.

<!-- ha-marketplace:exclude-start -->
1. Ein Backup von Home Assistant erstellen. Mit einem Administratorkonto **Einstellungen → Marketplace** öffnen und nach **ServerPulse** suchen.
2. **ServerPulse** auswählen und die stabile Version installieren. Für ausschließlich stabile Updates die Option für [Vorabversionen](https://contributors.home-assistant.io/marketplace/guides/releases/) deaktiviert lassen.

**Falls ServerPulse in der Suche fehlt**, die Schaltfläche unten oder im Marketplace **Über Link hinzufügen** verwenden. Als Adresse `https://github.com/ljschmitt/hass-serverpulse` eintragen und bei Nachfrage **Integration** wählen. Das Hinzufügen eines benutzerdefinierten Repositorys erfordert eine GitHub-Verbindung. Anschließend die stabile Version installieren.

[![ServerPulse im Home Assistant Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ljschmitt&repository=hass-serverpulse&category=integration)
<!-- ha-marketplace:exclude-end -->

Nur bei entsprechender Meldung Core neu starten. Nur bei der ersten Einrichtung unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **ServerPulse** suchen. Die Mobilgeräte für Standortmeldungen und neue Ziele auswählen. Ohne Auswahl bleibt Push aus. Der erste Start erzeugt ausschließlich pausierte Ziele.

Über **ServerPulse** in der Seitenleiste die Ziele kontrollieren. Die Verwaltung setzt ein aktives Administratorkonto voraus. Das Panel verwendet die authentifizierte Home-Assistant-WebSocket-Verbindung. Für die spätere Verwaltung ist keine Änderung an YAML erforderlich.

Die optionale Dashboard-Karte wird wie bei der Anycubic-Integration mitgeliefert. Unter **Einstellungen → Dashboards → Ressourcen** die URL `/serverpulse-card.js` als **JavaScript-Modul** eintragen. Im Dashboard eine manuelle Karte hinzufügen.

```yaml
type: custom:serverpulse-card
title: ServerPulse
show_references: false
```

Die Karte findet die Statussensoren automatisch. Optional begrenzt eine Liste unter `entities` die Anzeige auf ausgewählte Statussensoren. Sie zeigt Vorfälle zuerst und öffnet beim Antippen den HA-Detaildialog. Sie hat keine Verwaltungsfunktionen. Zugriff und Sichtbarkeit der Sensoren folgen den in HA vergebenen Rechten.

## Entitäten und Automationen

Jedes Ziel erhält ein eigenes Gerät mit dauerhaftem internem Schlüssel. Der sichtbare Gerätename folgt dem Zielnamen. Bei einer Umbenennung bleiben die eindeutigen Kennungen erhalten. Die konkreten Entitäts-IDs vergibt Home Assistant beim Anlegen. Sie können bei Namenskonflikten oder individuellen Umbenennungen abweichen.

| Entität am Gerät | Typ | Bedeutung |
|---|---|---|
| Status | Sensor | Verfügbar, Verdacht, Störung, Pausiert, Wartung, Unbekannt oder Standort unklar |
| Response time | Sensor in ms | Dauer der letzten Prüfung |
| Last check | Zeitstempel | Letzte abgeschlossene Messung |
| Last success | Zeitstempel | Letzte erfolgreiche Prüfung außerhalb der Wartung |
| Certificate expiry | Sensor in Tagen | Restlaufzeit des Zertifikats, nur für HTTPS |
| Problem | Binärsensor der Geräteklasse Problem | Bestätigter Dienstvorfall. Bei Referenzen zeigt er einen fehlgeschlagenen Test an. |

Das übergeordnete Gerät hat zwei weitere Entitäten. **Connection problem** zeigt einen gemeinsamen Ausfall an und bleibt ohne zwei aktuelle Referenzen unbekannt. **Pending notifications** zählt die ausstehenden Meldungen. Bei acht HTTPS-Zielen entstehen insgesamt 41 Sensoren und neun Binärsensoren.

Für eine eigene Automation am Zielgerät den Auslöser **Problem** und den Wechsel auf **Ein** verwenden. Bei aktiver integrierter Push-Funktion können zusätzliche Automationen doppelte Meldungen erzeugen. Das Statusattribut `reason` liefert den Grund. Weitere Attribute sind `target_ip`, `http_status`, `incident_since`, `last_check`, `response_ms` und `tls_warning`. Der Standort kann bei fehlender Internetverbindung selbst keinen externen Push garantieren.

## Konfiguration und Grenzen

Die neutrale Fassung startet mit zwei pausierten Referenzvorschlägen für Cloudflare und Google. Ein optionales lokales Profil namens `serverpulse_profile.json` im Konfigurationsverzeichnis liefert den vorgeschlagenen Empfänger und weitere Ziele bei der ersten Einrichtung. Die Datei enthält private Informationen und gehört weder in das Repository noch in Fehlerberichte. Bestehende Ziele werden beim Update aus der Datenbank geladen. Nach der Einrichtung kann das Profil separat gesichert und aus dem Konfigurationsverzeichnis entfernt werden.

- Nur freigegebene Ziele aktivieren. Vor einem Umzug Ziel-IP prüfen und nur bestätigte Zuordnungen gruppieren. Referenzen aus zwei unabhängigen Netzen wählen. Bei Status 301 oder 302 die endgültige URL direkt eintragen. Alle Redirects sind gesperrt. URLs mit Zugangsdaten, Parametern oder Fragmenten und interne IP-Adressen sind unzulässig. Inhaltstests lesen bis zu 256 KiB. Keine geheimen Texte als Prüfmerkmal eintragen.
- Beim Plesk-Profil das Textmerkmal der echten Loginseite kontrollieren. Das Nextcloud-Profil wertet Installation, Wartung und Upgradebedarf aus. Es prüft weder Benutzeranmeldung noch Synchronisation. Manuelle Tests aktiver Ziele verändern weder Alarmzähler noch Historie.
- Standardmäßig läuft jede Minute eine Prüfung mit maximal zehn Sekunden Laufzeit. Zwei aufeinanderfolgende Fehler bestätigen einen Vorfall, der nächste Erfolg schließt ihn. Das Panel zeigt die letzten 100 Messungen und 50 Vorfälle pro Ziel. Gültige Messungen bestimmen die Verfügbarkeit. Wartungen, Pausen, Lücken und Standortprobleme werden getrennt ausgewiesen.
- Unter **Einstellungen** die Mobilgeräte für Standortmeldungen und neue Ziele auswählen. Für bestehende Dienste **Empfänger auch für alle bestehenden Dienste ersetzen** nur markieren und bestätigen, wenn die Auswahl auch individuelle Einstellungen überschreiben soll. Das gilt auch für pausierte Dienste und bisher deaktivierte Benachrichtigungen.
- Unter **Dienst → Bearbeiten → Push-Empfänger** lassen sich einzelne Geräte unabhängig auswählen. Alle Häkchen entfernen deaktiviert Push für diesen Dienst. Ausstehende Meldungen an abgewählte Geräte entfallen. Fehlgeschlagene Übergaben werden je Gerät wiederholt.
- **Testnachricht senden** verwendet nach Bestätigung die gespeicherten Empfänger für Standortmeldungen. Eine erfolgreiche Übergabe an Home Assistant garantiert keine Zustellung am Smartphone.
- Während eines Core-Neustarts läuft auch die Überwachung nicht. Lücken können zu geschätzten Ausfalldauern führen. Ein zweiter Messort, ICMP, TCP, separate IPv4-/IPv6-Prüfungen, Quittieren und zusätzliche Langsamkeitsalarme sind zurückgestellt.

Ein Wechsel der URL oder des Prüfprofils startet nach Bestätigung eine neue Verfügbarkeitsstatistik. Ältere Messungen bleiben im Verlauf gekennzeichnet. Die Gerätekennung und die Wartungsfenster bleiben erhalten. Nach dem Wartungsende wartet ServerPulse vor der Zustellung ausstehender Meldungen auf das neue Prüfergebnis.

### TLS und Zertifikate

Bei HTTPS prüft ServerPulse den Zertifikatspfad anhand der von Python verwendeten Vertrauensanker, die Gültigkeitsdauer und den Hostnamen aus der URL. Ein abgelaufenes Zertifikat, ein falscher Hostname oder ein unbekannter Aussteller führen zu einem **TLS-Fehler**. ServerPulse bricht den Verbindungsaufbau ab. Es gibt keine Option zum Überspringen der Prüfung und keinen automatischen Wechsel auf HTTP.

Die Restlaufzeit in Tagen steht erst nach einem erfolgreichen TLS-Verbindungsaufbau zur Verfügung. Verwende für Webseiten nach Möglichkeit HTTPS. Nur das Webprofil erlaubt ausdrücklich eingetragene HTTP-Adressen. Dabei sind die Daten unverschlüsselt und es findet keine Zertifikatsprüfung statt.

## Speicherlimit

Unter **Einstellungen → Speicherlimit** eine Größe auswählen oder über **Eigener Wert** 8 bis 4096 MB eintragen. Für neue Installationen beträgt der Startwert 160 MB. Bei der Übernahme einer größeren Bestandsdatenbank wird der Startwert bei Bedarf mit Reserve angehoben. Die Grenze gilt für die ServerPulse-SQLite-Datei. Temporäre Arbeitsdateien, der Home-Assistant-Recorder und Sicherungen zählen separat.

Die Einstellungen zeigen das älteste verfügbare Messergebnis und eine Schätzung der Reichweite bei den aktuellen Intervallen. Die Schätzung verwendet 140 Byte pro Messung einschließlich Index. Fehlertexte, IP-Adressen und Vorfälle verändern den tatsächlichen Bedarf. Ein Hinweis warnt bei voraussichtlich zu geringer Reichweite.

Ab 95 % belegtem Platz entfernt ServerPulse beim Schreiben die ältesten Messungen in Blöcken. Die Größenbegrenzung kann den verfügbaren Messzeitraum verkürzen. Vorfälle, Einstellungen und ausstehende Meldungen sind davon ausgenommen. Reicht der Speicher trotz Bereinigung nicht aus, weist das Panel darauf hin. Dann das Limit erhöhen. Vor einer Verkleinerung mit möglichem Datenverlust fragt das Panel nach. Die Verkleinerung selbst kann kurzfristig zusätzlichen Platz benötigen.

## Sicherung, Update und Entfernung

Vollständiges HA-Backup einschließlich Konfiguration, Integrationsdateien und der SQLite-Datenbank unter `.storage/serverpulse.<Eintrag>.sqlite` erstellen. Für eine manuelle Kopie die Integration vorher deaktivieren.

Während Home Assistant die Konfiguration sichert, pausiert ServerPulse neue Prüfungen, die Zustellung von Meldungen und Änderungen. Das Panel bleibt lesbar und zeigt die Pause an. Nach dem Kopieren läuft die Überwachung automatisch weiter. Dabei können Messlücken entstehen. Meldet HA das Ende der Sicherung nicht, hebt ServerPulse die Pause nach 15 Minuten auf und protokolliert eine Warnung. Bei so langen Sicherungen die Datenbankkopie gesondert prüfen. Eine leere SQLite-Journaldatei neben der Datenbank ist normal.

ServerPulse bereinigt die Daten beim Start und danach stündlich. Standardmäßig bleiben Messwerte bis zu 30 Tage und Vorfälle 90 Tage ab ihrem Ende gespeichert. Offene Vorfälle bleiben erhalten. Die Fristen lassen sich unter **Einstellungen** ändern. Pro aktivem Ziel einschließlich Referenzen fallen bei einem Minutenintervall etwa 1.440 Messungen pro Tag an. SQLite nutzt freigegebene Seiten erneut. Die Dateigröße kann daher nach der Bereinigung gleich bleiben.

Zur Wiederherstellung eine abgeschottete Testinstanz ohne reale Benachrichtigungsziele verwenden. Den vollständigen gesicherten Konfigurationseintrag und die dazugehörige Datenbank gemeinsam wiederherstellen. Aktive Prüfungen und offene Meldungen laufen nach dem Start weiter. Bei Updates die Dateien der Integration aktualisieren und Core neu starten. Bei Problemen die vorherige Version und die zugehörige Sicherung zurückspielen.

Deaktivieren erhält die Daten. Entfernen des Konfigurationseintrags löscht die zugehörige lokale Datenbank und den Verlauf. Eine separat abgelegte Profildatei bleibt bestehen. Dashboard-Karte und Ressource bei Bedarf separat entfernen. Die Zielserver werden nicht verändert.

## Entwicklung

Python 3.14 und Chrome verwenden. Die Testabhängigkeiten stehen in `requirements-dev.txt`. Die Tests nutzen simulierte Dienstantworten, lokale TLS-Zertifikate und Browser mit Testdaten. Die Zusatzprüfung für echte Core-Klassen ist in [TESTPROTOKOLL.md](TESTPROTOKOLL.md) erläutert.

```powershell
python -m pytest -q
python scripts/sync_version.py --check
python package.py
```

Die ZIP-Datei in `build/` enthält die Integration einschließlich der Lizenz. Persönliche Prüfziele und Empfänger gehören in die lokale Home-Assistant-Konfiguration. Für Fehlerberichte, Screenshots und Tests ausschließlich fiktive Daten verwenden. CI-Prüfungen für Marketplace, Hassfest und lokale Tests liegen unter `.github/workflows/`.

## Lizenz

ServerPulse steht unter der [MIT-Lizenz](LICENSE).
