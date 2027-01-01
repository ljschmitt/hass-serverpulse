# ServerPulse 1.0.2 – Abnahme

## Wartungsversion 1.0.2

71 Tests unter Python 3.14 mit Chrome bestanden. Beide Anleitungen wurden als Markdown gerendert. Die Suche im Marketplace steht jeweils vor dem Hinweis zum Hinzufügen per Link. Die Schaltflächen verweisen auf das ServerPulse-Repository mit dem Typ `integration`. Beim simulierten Ausblenden der Installationsschritte bleiben die Hinweise zur Ersteinrichtung sichtbar.

## Wartungsversion 1.0.1

71 Tests unter Python 3.14 mit Chrome bestanden. Der neue TLS-Test verwendet ein abgelaufenes, lokal als vertrauenswürdig hinterlegtes Zertifikat mit passendem Hostnamen. Der direkte Verbindungsversuch bestätigt den Ablauf als Fehlerursache. ServerPulse meldet einen TLS-Fehler, ohne HTTP-Status oder Restlaufzeit auszugeben.

Der Pakettest prüft beide Übersetzungen und den Wegfall von `strings.json`. Eine isolierte Instanz von Home Assistant Core 2026.12.4 lud aus dem entpackten ZIP die deutschen und englischen Texte für die Einrichtung einschließlich Empfängerfeld und Abbruchmeldung. Einrichtung, Berechtigungen, Frontend-Dateien, Anlegen, Umbenennen, Neuladen und Entfernen eines Testziels wurden erfolgreich geprüft.

## Übergang zur stabilen Version

RC1 wurde nach einer geprüften Sicherung über den Marketplace installiert. Nach dem Core-Neustart blieben Konfiguration, Gerätezuordnungen, Entitätskennungen und Verlauf erhalten. Für alle aktiven Ziele lagen neue erfolgreiche Messungen vor. Panel, Karte und Symbole stimmten mit den veröffentlichten Dateien überein. Home Assistant meldete keine ServerPulse-Reparaturen oder Fehler im Systemprotokoll.

Im Installationspaket für 1.0.0 ändern sich gegenüber RC1 ausschließlich die Versionsangaben. Die [GitHub Actions für 1.0.0](https://github.com/ljschmitt/hass-serverpulse/actions?query=branch%3Av1.0.0) dokumentieren die erneuten Prüfungen.

## Ergebnis für RC1

70 Tests unter Python 3.14 mit Chrome bestanden. Ruff, die Syntaxprüfung beider JavaScript-Dateien, Versionsabgleich und Paketprüfung waren erfolgreich. Im isolierten Home Assistant Core 2026.12.4 blieb beim Löschen eines Ziels zunächst ein leeres Gerät zurück. Nach der Umstellung auf `async_remove_device` verschwanden das Gerät und seine Entitäten. Ein Regressionstest prüft, dass der Standort und fremde Geräte erhalten bleiben.

Für den Praxisnachweis zählen auch die bisherigen Beta-Versionen. Im Betrieb blieben die Konfiguration und die Geräte- und Entitätskennungen beim Update erhalten. Während einer dokumentierten Anbieterwartung erfasste ServerPulse mehrere gleichzeitige Dienstausfälle und unterschiedliche Rückkehrzeiten. Beide Referenzen blieben erreichbar. Im betroffenen Zeitraum gab es keine Messlücke. Aus der Vorfallhistorie lässt sich der Empfang einzelner Push-Nachrichten nicht ableiten.

### Isolierter Core-Test

Das ZIP wurde in ein leeres Konfigurationsverzeichnis entpackt. Core startete mit echtem Einrichtungsdialog, Geräte- und Entitätsregister, HTTP, WebSocket und Benutzerverwaltung. Nur lokale Verbindungen waren zugelassen. Nicht benötigte Cloud- und Bluetooth-Importe waren ersetzt. Die Tests setzen keine funktionsfähigen externen Zusatzdienste voraus.

- Ein Administrator legte ein Ziel an, benannte es um, lud die Integration neu und löschte es. Beim Umbenennen und Neuladen blieben die Kennungen gleich. Über HTTP geladene Panel- und Kartendateien stimmten bytegenau mit dem Paket überein.
- Ein reguläres Konto sah keinen Panel-Eintrag. Der WebSocket lehnte Lesen und Speichern mit `unauthorized` ab.
- Bei einem simulierten Ausfall nahm ein lokaler Testdienst die Meldung entgegen. Nach dem Beenden und erneuten Starten des Core-Prozesses blieb der Vorfall offen. Der nächste Erfolg erzeugte eine Messlücke im Verlauf und genau eine Entwarnung. Eine frische Instanz übernahm dieselbe gesicherte Störung ohne vorhandenen Empfänger und ohne Testversand.
- Aus einer geprüften HA-Sicherung wurden nur die Integrationsdaten mit Konfigurationseintrag, zugehörigen Registereinträgen und SQLite-Datenbank in einem separaten Core wiederhergestellt. Einstellungen, Ziele, Empfängerzuordnungen, Kennungen, Messwerte und Vorfälle wurden geprüft. Automatische Abfragen und Versand waren dabei unterbunden. Ein vollständiger HAOS-Systemrestore war nicht Teil des Tests.

### Last und Laufzeit

Bei sechs Runden im Minutenabstand starteten alle 120 Prüfungen innerhalb von zehn Sekunden. Maximale Verzögerung 0,425 s, mediane Antwortzeit 86 ms, keine Überlappungen oder Fehler. Von 20 lokalen HTTPS-Zielen antwortete eines je Runde erst nach fünf Sekunden. Der Prozess einschließlich Testserver benötigte in 306,72 s insgesamt 1,453 s CPU-Zeit (0,47 % eines Kerns). Der höchste abgetastete residente Speicher lag bei 83,63 MiB. Diese Werte gelten für den lokalen Testrechner und den damaligen Testaufbau.

Ein virtueller Tag mit 20 Zielen ergab 28.800 Messungen. Für RC1 ergänzen die bisherigen mehrtägigen Pi-Verläufe den Kurztest. Sie enthalten Abschlusszeitpunkte und gesonderte Lückenmarker. Die Startfrist lässt sich daraus nicht nachträglich messen. Ein durchgehender 24-Stunden-Lauf mit 20 Zielen auf dem Pi wird nicht als bestanden ausgewiesen.

## Beta 12

67 Tests unter Python 3.14 mit Chrome bestanden. Ruff, JavaScript-Syntax, Versionsabgleich und ZIP-Prüfung waren erfolgreich. Die Sprachtests wechseln im selben Browser zwischen Deutsch und Englisch. Sie prüfen Filter, Detailansicht, Fehlertexte, Einstellungen bei 360 Pixel Breite, das Speichern eines frei gewählten deutschen Namens und die separat geladene Dashboard-Karte. Die Beispielbilder in `docs/` stammen aus dem Browser mit fiktiven Daten. Der Test erzeugt seine eigenen Dateien in `build/`.

## Beta 11

66 Tests unter Python 3.14 mit Chrome bestanden. Die Tests in `tests/test_maintenance.py` prüfen Adress- und Profilwechsel, getrennte Messreihen nach erneutem Öffnen der Datenbank, Wartungsende mit verzögertem Prüfergebnis sowie erfolgreichen und weiterhin gestörten Dienst. Die Einstellungsansicht zeigt die älteste Messung und eine Schätzung für das Speicherlimit.

## Marketplace und Paket

`tests/test_package.py` erstellt das ZIP in einem temporären Verzeichnis und prüft den Lizenztext, die Monitoring-Kategorie und die Abmessungen der hellen und dunklen PNG-Symbole bei einfacher und doppelter Auflösung.

## HA-Sicherung

`tests/test_backup.py` erfasst die SQLite-Dateien während einer Transaktion und öffnet sie nach dem Commit als TAR-Quellen. Der Test prüft Rollback, Lesbarkeit während der Sicherung, Integrität der Datenbankkopie und Wiederaufnahme der Messungen. Weitere Fälle decken laufende Abfragen, erfolgreiche und fehlgeschlagene Zustellungen, doppelte Aufrufe, Beenden während der Sicherung und ein fehlendes Sicherungsende ab. Die Prüfung mit Core-Klassen ruft die beiden Sicherungsfunktionen am aktiven Worker auf. Die isolierte Wiederherstellung eines vollständigen HA-Systems bleibt ein eigener Test.

## Aktivierung und erste Messung

Der Browsertest aktiviert ein umbenanntes Ziel im Formular und anschließend aus der gefilterten Liste. Er prüft die Zwischenanzeige sowie Erfolg und Fehlversuch ohne Neuladen, auch mit geöffneten Details. Ein weiterer Test bearbeitet ein Ziel während der ersten Prüfung und prüft, dass nur das Ergebnis der aktuellen Konfiguration gespeichert wird.

## Speicherlimit

Ein lokaler Test schreibt 85.000 Messungen bei 8 MB Limit. Er prüft die tatsächliche Dateigröße, die Rotation der ältesten Einträge, den Erhalt der jüngsten Messung, ausstehender Nachrichten und offener Vorfälle sowie die Grenze nach erneutem Öffnen. Eine weitere Datenbank wird nach Bestätigung verkleinert. Reicht ein kleineres Limit für die geschützten Daten nicht aus, wird die Änderung abgelehnt. Im Browser werden Auswahl und eigener Wert geprüft.

## Dialoge und Aufbewahrung

Der Browsertest öffnet einen langen Verlauf mit 110 simulierten Messungen und prüft die Anzeige der letzten 100. Auf Desktop und Mobilgerät bleibt das Schließen-X am selben Ort und funktioniert am Ende des Dialogs. Ein zusätzlicher Test kontrolliert die Zeitgrenzen für Messungen und abgeschlossene Vorfälle sowie den Erhalt offener Vorfälle.

## Mehrere Empfänger

Eine lokale SQLite-Datenbank mit dem bisherigen Warteschlangenformat wurde zweimal geöffnet. Die Prüfung umfasst Einzelempfänger, deaktivierte Meldungen, vorhandene Messzeitpunkte und ausstehende Zustellversuche. Simulierte Dienste prüfen getrennte Wiederholungen, doppelte und ungültige Einträge, Entwarnungen, Testnachrichten mit Teilausfall und den Entzug von Empfängern. Der Browsertest deckt die Auswahl für neue Ziele, einzelne Dienste und die bestätigte Übernahme für bestehende Dienste ab.

## Statusfilter

Der Browsertest prüft alle vier Filter mit Klick, Touch und Tastatur, die Kombination mit Gruppen, leere Trefferlisten und einen Vorfall am Messstandort. Nach einer simulierten Aktualisierung ändern sich die Treffer und der Fokus bleibt auf dem aktiven Filter. Die Referenzen bleiben sichtbar. Die eingebettete Oberfläche wurde zusätzlich mit dem neuen Panel und gesperrten Schreibzugriffen geprüft.

Der Test simuliert außerdem eine bestätigte Störung und einen einzelnen Fehlversuch. Er prüft ihre Reihenfolge und die Rückkehr zur vorherigen Sortierung nach einer erfolgreichen Prüfung.

## Speichern im eingebetteten Panel

Beim Speichern in der vorherigen Beta löste die Iteration über die Formularfelder im Shadow DOM einen JavaScript-Fehler aus. Der Regressionstest reproduziert diese Einschränkung und prüft das Speichern von Einstellungen einschließlich des Werts 0, das Anlegen und Umbenennen eines Ziels und die Wartungsplanung. In der Home-Assistant-Oberfläche mit abgefangenen Schreibzugriffen wurde genau eine Übermittlung des geänderten Werts, das Schließen des Dialogs und die Bestätigung geprüft.

## Ausgeführt

- Früherer Stand mit 56 automatisierten Tests unter Windows mit Python 3.14, Chrome und lokalen Testzielen. Die HTTP-Prüfungen laufen mit kontrollierten Antworten und einer temporären TLS-Gegenstelle auf dem eigenen Rechner.
- Zusätzliche Prüfung mit dem Python-Paket von Home Assistant Core 2026.12.2 in einem temporären Konfigurationsverzeichnis. Die echte HA-Zustandsverwaltung enthält 50 unterschiedliche Entitäten, davon 41 Sensoren und neun Binärsensoren. Die reale WebSocket-Berechtigungsprüfung lehnt ein reguläres Konto ab. Die echte Formularvalidierung nimmt die neutrale Vorauswahl an.
- Für das Testziel wurden 241 ms und 12 Tage als getrennte Sensorwerte gelesen. Der Problemsensor wechselte im simulierten Verlauf von aus auf ein und zurück. Die Entitäten wurden für diesen Test mit künstlichen Entitäts-IDs auf eine nachgebildete Plattform gesetzt. Geräte- und Entitätsregister, Konfigurationseintrag und nicht verwendete Cloud- und Bluetooth-Importe sind im Test ersetzt. Kein vollständiger HA-Systemstart.
- Seitenleisten-Panel mit 1280 und 360 Pixeln Breite im Browser, Anlegen und Umbenennen, Validierungsfehler und Dialoge. Die Karte zeigte bei drei Beispieldiensten den Ausfall zuerst, blendete die Referenz aus und löste das Ereignis für den HA-Detaildialog aus. Home-Assistant-Frontend und Benutzerrechte wurden im Browser simuliert.
- Versionsabgleich, Python-Lint, JavaScript-Syntax, Kontrolle der ZIP-Dateiliste und Abgleich mit den Quellen. Das neutrale ZIP enthält nur die Integration.

## Bezug zur Abnahme

| Fall | Nachweis für RC1 |
|---|---|
| A01 Einrichtung | Core-Register, Bedienung im Browser, manuelle Prüfung ohne Statistikeintrag, Pausieren und Löschen |
| A02 Kurzstörung | Erfolg, Timeout und Erfolg ohne Alarm und Entwarnung |
| A03 Panel | Getrennter Alarm bei erreichbarer Website. Zusätzlicher Test mit mehreren Diensten, stabilen Referenzen und verzögerter Rückkehr nach HTTP 503 |
| A04 Nextcloud | Gesunder Status, Wartung, Upgrade, fehlende Felder und HTML mit HTTP 200 |
| A05 TLS | Lokale HTTPS-Verbindungen mit 13, 2 und 90 Tagen Restlaufzeit, einmalige Warnungen, Erneuerung, abgelaufenes Zertifikat, falscher Hostname und unbekannte CA. DNS-Antworten im Test kontrolliert |
| A06 Standort | Simulierter Ausfall beider Referenzen und mehrerer Dienste, unterbrochener Versand, eine Standortmeldung bei Rückkehr und erneute Bestätigung nur des verbleibenden Fehlers |
| A07 Wartung | Gruppenwartung, verzögerte Ergebnisse, Fortbestand und Ende einer Störung |
| A08 Neustart | Core-Prozessneustart mit offenem Vorfall, stabilen Kennungen, Messlücke und einmaliger Entwarnung |
| A09 Push | Bisherige Empfangsbestätigung als Praxisnachweis. Ausfälle und Wiederholungen mit lokalen Testdiensten, kein neuer Telefonversand |
| A10 Sicherheit | Echte HA-Rollen, gesperrte lokale Ziele und Weiterleitungen. Markierter Antwortinhalt fehlt in Verlauf, Zustand, Testnachrichten und erfassten Logs |
| A11 Dauerbetrieb | Für RC1 kombiniert aus Pi-Betrieb, lokal gemessener Startfrist und virtuellem Tag. Die exakte Langzeitquote bei 20 Zielen bleibt ungemessen |
| A12 Statistik | 80 % aus acht Erfolgen und zwei Fehlern, getrennte Wartungs- und Lückenmarker sowie Aufbewahrungsfristen |
| A13 Wiederherstellung | Isolierter Restore der Integration, zusätzlicher offener Testvorfall und Browserwarnung bei fehlendem Empfänger |

## Reproduzieren

Mit Python 3.14, Chrome und den Paketen in `requirements-dev.txt` im Projektverzeichnis ausführen.

```sh
python -m pytest -q
python -m scripts.load_check --rounds 6
python scripts/sync_version.py --check
python package.py
```

Der Lasttest verwendet ausschließlich lokale HTTPS-Antworten, ein temporäres Zertifikat und eine eigene SQLite-Datei. Er gibt den Fortschritt auf stderr und die Messwerte als JSON auf stdout aus. Für `python -m scripts.core_smoke` ist zusätzlich die lokale Core-Umgebung erforderlich. Das Skript prüft einzelne Core-Klassen. Der isolierte Core-Start und die Wiederherstellung wurden separat durchgeführt. Sicherungen, persönliche Konfiguration und Laborprotokolle bleiben außerhalb des Projekts.

## GitHub Actions

Im [ersten Lauf](https://github.com/ljschmitt/hass-serverpulse/actions/runs/50667316945) bestanden die Offline-Tests und Hassfest. Damals war das Repository privat. Nach der Freigabe zur öffentlichen Nutzung meldete die Marketplace-Prüfung fehlende Lizenz, Themen und Markenbilder. Seit Beta 10 sind Lizenz, Themen und Markenbilder vorhanden. [Beta 11](https://github.com/ljschmitt/hass-serverpulse/actions/runs/53158524722) und [Beta 12](https://github.com/ljschmitt/hass-serverpulse/actions/runs/53159237741) bestanden alle drei Jobs. Die [Prüfläufe für RC1](https://github.com/ljschmitt/hass-serverpulse/actions?query=branch%3Av1.0.0-rc.1) dokumentieren den Stand des Tags. Die Katalogprüfung ist unabhängig von der Installation über den Repository-Link.
