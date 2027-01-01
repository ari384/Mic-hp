[app]

title = Mic WiFi HP
package.name = micwifihp
package.domain = org.micwifihp

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0

requirements = python3,kivy,pyjnius

orientation = portrait
fullscreen = 0
android.permissions = RECORD_AUDIO, INTERNET, ACCESS_WIFI_STATE, FOREGROUND_SERVICE, FOREGROUND_SERVICE_MICROPHONE, WAKE_LOCK
android.api = 33
android.minapi = 21
android.accept_sdk_license = True
p4a.branch = develop

services = micservice:service.py

[buildozer]

log_level = 2
warn_on_root = 1
