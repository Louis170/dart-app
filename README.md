# Darts und Bier, mein Lebenselixier

Dart-App für Android. Das Handy steht auf einem Stativ, erkennt die Treffer mit der Kamera, sagt sie an, rechnet und zeigt immer das beste nächste Ziel. Zehn Spielmodi, natürliche Stimme, Musik in spannenden Momenten, TV-Ansicht im WLAN, Updates direkt aus diesem Repository.

## Installieren
[`update/bullseye.apk`](update/bullseye.apk) laden und auf dem Handy öffnen. Danach meldet die App neue Versionen selbst.

## Aufbau
- `app/` Android-App (Kamera, Sprachansage, TV-Server, Updater). Oberfläche und Spiellogik in `app/src/main/assets/www`.
- `vision/` Erkennung: Scheibe finden (`Vision.kt`), Gitter über Knotenpunkte in jedem Bild nachführen (`Tracker.kt`), Dauerscan nach neuen Darts (`Eye.kt`).
- `tool/` Testprogramm für Fotos und Videos am PC.
- `ml/` Bildgenerator (`render.c`, `gen.py`), Training (`train.py`) und Messung.

## Bauen
`gradle :app:assembleRelease`. Für signierte Versionen gehört der feste Schlüssel nach `key/` (`bullseye.jks`, `key.properties`). **Der Schlüssel liegt absichtlich nicht hier.** Ohne denselben Schlüssel nimmt Android kein Update an.

## Neue Version veröffentlichen
`versionCode` und `versionName` in `app/build.gradle.kts` erhöhen, bauen, die APK nach `update/bullseye.apk` legen und `update/version.json` (Version, Text, SHA-256) anpassen. Beides in einem Commit nach `main`.

## Quellen
- Training: selbst erzeugte 3D-Bilder und Fotos aus dem DeepDarts-Datensatz (McNally u. a., 2021, DOI 10.21227/05e7-xs69).
- Zusätzliche echte Fotos: dartscribe (geforcefan, Hugging Face, CC BY-SA 4.0), nur zum Training und Messen, Bilder sind nicht enthalten.
- Stadion-Moderator: 266 vorab erzeugte Clips mit Chatterbox Multilingual (Resemble AI, MIT), Hall, Jubel und Bass selbst berechnet, keine echte Person nachgeahmt.
- Stimme "Sprecher": vorproduzierte Ansagen in `assets/sprecher`, erzeugt mit Qwen3-TTS (Apache 2.0). Die Stimme ist aus einer Beschreibung entstanden und keiner echten Person nachgebildet.
- Stimme: Piper-Modell "thorsten_emotional" (Thorsten-Voice, CC0), Sprachausgabe über sherpa-onnx (Apache 2.0), Aussprachedaten von eSpeak NG (GPL 3).
- Musik und Holztexturen: selbst erzeugt.
- Schriften: Barlow und Barlow Condensed (SIL Open Font License).
