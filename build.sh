#!/bin/sh
# Builds dist/FamilyChristmasWallpaper_v1.0.apk. Needs a JDK and the Android SDK
# (build-tools 35.0.0, platform android-34).
#   ANDROID_HOME=/path/to/sdk KEYSTORE=/path/to/key.jks KEYSTORE_PASS=... ./build.sh
set -eu
cd "$(dirname "$0")"
BT="$ANDROID_HOME/build-tools/35.0.0"; JAR="$ANDROID_HOME/platforms/android-34/android.jar"
OUT="$(mktemp -d)"; trap 'rm -rf "$OUT"' EXIT; mkdir -p "$OUT/classes" dist
APK=dist/FamilyChristmasWallpaper_v1.0.apk
"$BT/aapt2" compile --dir android/res -o "$OUT/res.zip"
"$BT/aapt2" link -o "$OUT/base.apk" -I "$JAR" --manifest android/AndroidManifest.xml \
    -A android/assets --java "$OUT/gen" -0 mp4 "$OUT/res.zip"
javac -nowarn -source 8 -target 8 -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" -d "$OUT/classes" \
    $(find android/src "$OUT/gen" -name '*.java')
"$BT/d8" --release --min-api 26 --lib "$JAR" --output "$OUT" $(find "$OUT/classes" -name '*.class')
(cd "$OUT" && zip -q base.apk classes.dex)
"$BT/zipalign" -f -p 4 "$OUT/base.apk" "$OUT/aligned.apk"
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass env:KEYSTORE_PASS \
    --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
    --out "$APK" "$OUT/aligned.apk"
rm -f "$APK.idsig"
"$BT/apksigner" verify --verbose "$APK" | head -4
ls -l "$APK"
