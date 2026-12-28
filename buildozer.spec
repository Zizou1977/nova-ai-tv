[app]

title = NOVA AI TV
package.name = novaaitv
package.domain = org.novaaitv

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf

version = 1.0

requirements = python3,kivy==2.3.0,ffpyplayer,openssl,certifi,pyjnius

orientation = landscape
fullscreen = 1

# Permissions Android (Internet pour les flux TV / IA + stockage)
android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

# Configuration Android SDK / NDK stable
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

# Empêcher le blocage sur les flux HTTP non sécurisés (IPTV / M3U)
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 0
