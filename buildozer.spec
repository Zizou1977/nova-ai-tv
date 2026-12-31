[app]
title = NOVA AI TV
package.name = novaaitv
package.domain = org.novaaitv
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 1.0
requirements = python3==3.11.11,hostpython3==3.11.11,kivy==2.3.1,openssl,pyjnius
orientation = portrait
fullscreen = 1

android.permissions = INTERNET,ACCESS_NETWORK_STATE,WAKE_LOCK
android.manifest.application_arguments = android:usesCleartextTraffic="true"

android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.archs = arm64-v8a
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 1
