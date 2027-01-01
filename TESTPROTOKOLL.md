# Lokale Entwicklungsprüfung 0.2.0-beta.12

Für die Entwicklungstests wurden weder echte Push-Nachrichten versendet noch überwachte Domains abgefragt. Die Ergebnisse sind Entwicklungsnachweise. Die Abnahme aller Muss-Anforderungen steht aus.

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

| Fälle | Lokaler Nachweis | Ausstehend |
|---|---|---|
| A01, A03 | Gerätezustände, stabile eindeutige Schlüssel, Hinzufügen, Umbenennen und Entfernen, Panelalarm getrennt von Website | Echte HA-Geräteverwaltung, Ressourcenregistrierung und Entitäts-IDs nach Neustart |
| A02, A04, A05 | Kurzstörung ohne Alarm, Nextcloud-Antworten, falscher TLS-Hostname und unbekannte CA, Warnungen und Erneuerung | Testumgebung mit vollständigem DNS- und Zertifikatsweg |
| A06, A07 | Gemeinsamer Ausfall, zeitversetzte Referenzen, erneute Bestätigung, Gruppenwartung | Test über wechselnde Netzwerkzustände am Messstandort |
| A08, A09 | Erneutes Öffnen der Datenbank, Lücke, geschätzte Dauer, Rückstellung und Zusammenfassung, Ersatzdienst für Push | Core-Neustart, Bestätigung am freigegebenen Telefon und reale Wiederholung |
| A10 | Rollenprüfung, gesperrte lokale Adressen, gemischte DNS-Antworten, Weiterleitung und Testgeheimnis | Vollständiger Benutzer- und Protokolltest mit echter HA-Oberfläche |
| A11 | 19 Ziele liefen bei einer blockierten Prüfung weiter. Virtueller Tag mit 20 Zielen und 28.800 Ergebnissen | 24 reale Stunden auf dem Raspberry Pi einschließlich CPU, RAM und 99-Prozent-Frist |
| A12, A13 | 80 Prozent aus acht Erfolgen und zwei Fehlern, ausgeschlossene Messungen, Aufbewahrung, SQLite-Wiederherstellung | HA-Sicherung und Wiederherstellung auf zweiter Testinstallation |

## Reproduzieren

Die regulären Tests verwenden `python -m pytest -q`. Für `python -m scripts.core_smoke` ist zusätzlich die lokale Core-Umgebung mit den benötigten Importabhängigkeiten erforderlich. Das Skript arbeitet ohne Zugangsdaten. Es startet keine externen Prüfungen.

## GitHub Actions

Im [ersten Lauf](https://github.com/ljschmitt/hass-serverpulse/actions/runs/50667316945) bestanden die Offline-Tests und Hassfest. Damals war das Repository privat. Nach der Freigabe zur öffentlichen Nutzung meldete die Marketplace-Prüfung fehlende Lizenz, Themen und Markenbilder. Seit Beta 10 sind Lizenz, Themen und Markenbilder vorhanden. [Beta 11](https://github.com/ljschmitt/hass-serverpulse/actions/runs/53158524722) bestand alle drei Jobs. Die Katalogprüfung ist unabhängig von der Installation über den Repository-Link.
