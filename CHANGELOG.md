# Änderungen

## 1.0.2

- Die englische und deutsche Installationsanleitung beginnen mit der Suche nach ServerPulse im Marketplace. Der Repository-Link hilft weiter, wenn die Suche noch keinen Treffer liefert.
- Die Überwachung und die gespeicherte Konfiguration bleiben unverändert.

## 1.0.1

- Die Einrichtung lädt ihre Texte aus den deutschen und englischen Übersetzungsdateien. Die doppelte englische Sprachdatei entfällt.
- Die Anleitungen erläutern die TLS-Prüfung. Ein neuer Regressionstest prüft die Ablehnung eines abgelaufenen Zertifikats bei passendem Hostnamen und vertrauenswürdigem Aussteller.
- Die Prüfregeln und die gespeicherte Konfiguration bleiben unverändert.

## 1.0.0

Erste stabile Version für Home Assistant Core ab 2026.12.0.

- ServerPulse überwacht öffentliche HTTP- und HTTPS-Dienste, Plesk, Nextcloud und TLS-Zertifikate. Zwei Referenzdienste helfen dabei, Störungen am Messstandort zu erkennen.
- Panel und Dashboard-Karte unterstützen Deutsch und Englisch. Wartungsfenster, Push-Empfänger und die Aufbewahrung des lokalen Verlaufs lassen sich im Panel einstellen.
- Gegenüber RC1 bleibt die Funktion unverändert. Bestehende Installationen können nach einer Sicherung direkt aktualisiert werden.

## 1.0.0-rc.1

- Beim Löschen eines Ziels entfernt ServerPulse das zugehörige Gerät über die aktuelle Home-Assistant-Schnittstelle. Bisher konnte nach dem Löschen ein leeres Gerät zurückbleiben.
- Die Abnahme umfasst jetzt auch die Wiederherstellung in einer isolierten Core-Instanz, einen Neustart mit offenem Vorfall und einen lokalen HTTPS-Lasttest. Das [Testprotokoll](TESTPROTOKOLL.md) ordnet die Ergebnisse den einzelnen Prüffällen zu.

## 0.2.0-beta.12

- Das Panel und die Dashboard-Karte folgen der Profilsprache in Home Assistant. Die Ansicht ist auf Deutsch und Englisch verfügbar. Statuswerte für Automationen und Push-Texte bleiben unverändert.
- Die Dokumentation enthält einen Marketplace-Link und Beispielbilder mit fiktiven Daten. Vorlagen für Fehler und Wünsche sowie ein vertraulicher Meldeweg für Sicherheitsprobleme ergänzen das Repository.

## 0.2.0-beta.11

- Beim Wechsel der URL oder des Prüfprofils bleiben Wartungen erhalten. Eine neue Messreihe trennt die Verfügbarkeit von den früheren Messungen.
- Nach Wartungsende wartet der Versand ausstehender Meldungen auf das aktuelle Prüfergebnis.
- Die Einstellungen zeigen die älteste Messung und die geschätzte Reichweite des Speicherlimits. Neue Installationen starten mit 160 MB. Bestehende Limits bleiben erhalten.

## 0.2.0-beta.10

- ServerPulse erhält ein grünes Schild mit Pulslinie und den Initialen SP für helle und dunkle Oberflächen.
- Der Marketplace ordnet die Integration der Kategorie Monitoring zu. Das Repository enthält die MIT-Lizenz und passende GitHub-Themen.
- Das ZIP-Paket enthält die Lizenz und alle vier Symbolvarianten. Die Überwachung und die gespeicherten Einstellungen bleiben unverändert.

## 0.2.0-beta.9

- ServerPulse hält SQLite-Schreibvorgänge während der HA-Sicherung an. Das Rollback-Journal wird beim Commit geleert und bleibt für die Sicherung erreichbar.
- Das Panel zeigt die Sicherungspause an. Bei ausbleibender Abschlussmeldung setzt die Überwachung nach 15 Minuten automatisch wieder ein.

## 0.2.0-beta.8

- Nach dem Aktivieren zeigt das Panel „Erste Prüfung“ und übernimmt das Ergebnis automatisch in Liste und geöffnete Details. Die Überwachung führt dafür keine zusätzliche Testanfrage aus.
- Ein Filter, der den gerade geänderten Dienst ausblenden würde, wird zurückgesetzt. Passende Filter bleiben ausgewählt.
- Wird ein Dienst während seiner ersten Prüfung erneut bearbeitet, startet der nächste Prüflauf mit den geänderten Daten, sobald die bisherige Prüfung abgeschlossen ist.

## 0.2.0-beta.7

- Das Speicherlimit für die ServerPulse-Datenbank lässt sich in den Einstellungen auswählen oder als eigener Wert in MB eingeben. Die Anzeige zeigt Dateigröße und belegten Platz.
- Bei 95 % Belegung werden die ältesten Messwerte entfernt. Zeitliche Aufbewahrung, Vorfälle und ausstehende Nachrichten bleiben von dieser Platzbereinigung getrennt. Eine Verkleinerung mit möglichem Datenverlust erfordert eine Bestätigung.

## 0.2.0-beta.6

- Titel und Schließen-Schaltfläche bleiben in allen Dialogen sichtbar, auch beim Scrollen durch lange Messverläufe und Formulare.

## 0.2.0-beta.5

- Für Standortmeldungen, neue Ziele und einzelne Dienste können mehrere Mobilgeräte ausgewählt werden. Bestehende Dienste behalten ihre Auswahl, bis die Übernahme für alle ausdrücklich bestätigt wird.
- ServerPulse übernimmt bisherige Empfänger und ausstehende Nachrichten. Fehlgeschlagene Übergaben werden für jedes Gerät einzeln wiederholt. Testnachrichten zeigen an, für welche Geräte die Übergabe fehlgeschlagen ist.

## 0.2.0-beta.4

- Bestätigte Störungen stehen an erster Stelle. Dienste mit einem ersten Fehlversuch folgen direkt dahinter. Nach der Erholung kehren sie an ihre bisherige Position zurück.
- Die vier Kacheln filtern die Diensteliste per Klick, Touch oder Tastatur. Ein Häkchen kennzeichnet die Auswahl.
- Status und Gruppe lassen sich kombinieren. Die Filter bleiben bei der automatischen Aktualisierung erhalten. Warnungen und Referenzziele sind immer sichtbar.

## 0.2.0-beta.3

- Speichern im Home-Assistant-Panel funktioniert wieder für Einstellungen, Ziele und Wartungsfenster. Das Panel liest die Eingabefelder direkt aus.
- Während des Speicherns sperrt das Panel den Button gegen Mehrfachklicks. Bei Fehlern bleibt das Formular mit einer sichtbaren Meldung geöffnet.

## 0.2.0-beta.2

- Die Integration heißt jetzt ServerPulse. Domain und Seitenleistenpfad lauten serverpulse, die Karte heißt custom:serverpulse-card. SchmittIT bleibt als Hersteller hinterlegt.
- Die neue Domain wird als eigenständige Integration eingerichtet. Die erste lokale Beta wurde nicht produktiv installiert. Es gibt keine automatische Übernahme einer älteren Testdatenbank.

## 0.2.0-beta.1

- Native Home-Assistant-Integration mit Einrichtung über Geräte & Dienste, Seitenleisten-Panel und mitgelieferter Dashboard-Karte.
- Eigene Geräte, Sensoren und Binärsensoren mit stabilen Kennungen. Push über registrierte Companion-App-Aktionen.
- Übernahme der Prüfprofile, der Alarmregeln, der Wartungen und der SQLite-Historie aus dem lokalen Prototyp. Die neue Integration startet mit einer eigenen Datenbank.
- Getrennte Pakete für neutrale Weitergabe und private Ersteinrichtung. Alle Ziele bleiben bis zur Freigabe pausiert.
- Der App-Prototyp 0.1.0 ist ein separater lokaler Entwicklungsstand. Er wird für die Integration nicht benötigt.
