# Änderungen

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
