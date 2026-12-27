[app]
title = MyLive TV
package.name = mylivetv
package.domain = org.tvapp
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

# Modules essentiels pour le streaming vidéo HTTPS sur Android
requirements = python3==3.11.9,hostpython3==3.11.9,kivy==2.3.0,ffpyplayer,openssl,pyjnius

# Permissions Android
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# Autoriser les flux HTTP non chiffrés (utile pour certains flux IPTV)
android.manifest.application_arguments = android:usesCleartextTraffic="true"

# Architecture téléphone moderne (Samsung A71, etc.)
android.archs = arm64-v8a
