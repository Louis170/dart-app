# Bullseye

Dart-App für Android. Das Handy steht auf einem Stativ, erkennt die Treffer mit der Kamera, sagt sie an, rechnet und zeigt immer das beste nächste Ziel. Zehn Spielmodi, TV-Ansicht im WLAN, Updates direkt aus diesem Repository.

## Installieren
[`update/bullseye.apk`](update/bullseye.apk) laden und auf dem Handy öffnen. Danach meldet die App neue Versionen selbst.

## Aufbau
- `app/` Android-App (Kamera, Sprachansage, TV-Server, Updater). Oberfläche und Spiellogik in `app/src/main/assets/www`.
- `vision/` Erkennung: Scheibe finden, Gitter anpassen, Dart-Linie und Spitze bestimmen, Wurf und Herausziehen unterscheiden.
- `tool/` Testprogramm für Fotos und Videos am PC.
- `ml/` Bildgenerator (`render.c`, `gen.py`), Training (`train.py`) und Messung.

## Bauen
`gradle :app:assembleRelease`. Für signierte Versionen gehört der feste Schlüssel nach `key/` (`bullseye.jks`, `key.properties`). **Der Schlüssel liegt absichtlich nicht hier.** Ohne denselben Schlüssel nimmt Android kein Update an.

## Neue Version veröffentlichen
`versionCode` und `versionName` in `app/build.gradle.kts` erhöhen, bauen, die APK nach `update/bullseye.apk` legen und `update/version.json` (Version, Text, SHA-256) anpassen. Beides in einem Commit nach `main`.

## Quellen
- Training: selbst erzeugte 3D-Bilder und Fotos aus dem DeepDarts-Datensatz (McNally u. a., 2021, DOI 10.21227/05e7-xs69).
- Schriften: Barlow und Barlow Condensed (SIL Open Font License).
