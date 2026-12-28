[app]
title = NOVA AI TV
package.name = novaaitv
package.domain = org.novaaitv
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 1.0

# Laisser python-for-android gérer automatiquement hostpython3 et sdl2
requirements = python3,kivy==2.3.0,ffpyplayer,openssl,certifi,pyjnius

orientation = portrait
fullscreen = 1

android.permissions = INTERNET,ACCESS_NETWORK_STATE,WAKE_LOCK
android.manifest.application_arguments = android:usesCleartextTraffic="true"

# Garder une combinaison stable pour Kivy 2.3.0 + ffpyplayer
requirements = python3,kivy==2.3.0,ffpyplayer,openssl,certifi,pyjnius

android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True


[buildozer]
log_level = 2
warn_on_root = 1
