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

android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

# Versions Android SDK / NDK / Build-Tools verrouillées et stables
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.build_tools_version = 33.0.2
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 0
