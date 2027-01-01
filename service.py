import socket
import json
import os
import array
from jnius import autoclass

PythonService = autoclass('org.kivy.android.PythonService')
Context = autoclass('android.content.Context')
AudioRecord = autoclass('android.media.AudioRecord')
AudioFormat = autoclass('android.media.AudioFormat')
MediaRecorderAudioSource = autoclass('android.media.MediaRecorder$AudioSource')
PowerManager = autoclass('android.os.PowerManager')
WifiManager = autoclass('android.net.wifi.WifiManager')
NotificationBuilder = autoclass('android.app.Notification$Builder')
NotificationChannel = autoclass('android.app.NotificationChannel')
NotificationManager = autoclass('android.app.NotificationManager')
BuildVersion = autoclass('android.os.Build$VERSION')

def keep_mic_alive(service):
    channel_id = "mic_hp_channel"
    if BuildVersion.SDK_INT >= 26:
        channel = NotificationChannel(
            channel_id,
            "Mic WiFi HP Background",
            NotificationManager.IMPORTANCE_LOW
        )
        notif_manager = service.getSystemService(Context.NOTIFICATION_SERVICE)
        notif_manager.createNotificationChannel(channel)
        builder = NotificationBuilder(service, channel_id)
    else:
        builder = NotificationBuilder(service)

    icon_id = service.getApplicationInfo().icon
    notification = builder \
        .setContentTitle("Mic WiFi HP Aktif (HD)") \
        .setContentText("Mengirim suara jernih ke TV...") \
        .setSmallIcon(icon_id) \
        .setOngoing(True) \
        .build()

    service.startForeground(2, notification)

    power_manager = service.getSystemService(Context.POWER_SERVICE)
    wake_lock = power_manager.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "MicHP::StreamWakeLock")
    wake_lock.acquire()

    # Kunci Wi-Fi agar tidak masuk mode hemat daya saat layar HP mati
    wifi_manager = service.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
    wifi_lock = wifi_manager.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "MicHP::WifiLock")
    wifi_lock.acquire()

    return wake_lock, wifi_lock

def boost_volume(raw_bytes, gain=2.5):
    """Menaikkan volume mikrofon secara bersih tanpa pecah (clipping limiter)"""
    samples = array.array('h')
    samples.frombytes(raw_bytes)
    for i in range(len(samples)):
        val = int(samples[i] * gain)
        if val > 32767:
            val = 32767
        elif val < -32768:
            val = -32768
        samples[i] = val
    return samples.tobytes()

def start_mic_stream():
    service = PythonService.mService
    wake_lock, wifi_lock = keep_mic_alive(service)

    tv_ip = '10.55.24.151'
    config_path = os.path.join(service.getFilesDir().getAbsolutePath(), 'config.json')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                tv_ip = json.load(f).get('tv_ip', tv_ip)
        except Exception:
            pass

    tv_port = 5005
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Gunakan 48000Hz (frekuensi asli hardware Android TV)
    sample_rate = 48000
    channel_in = AudioFormat.CHANNEL_IN_MONO
    encoding = AudioFormat.ENCODING_PCM_16BIT
    min_buf = AudioRecord.getMinBufferSize(sample_rate, channel_in, encoding)
    chunk_size = 2048

    recorder = AudioRecord(
        MediaRecorderAudioSource.MIC,
        sample_rate, channel_in, encoding, max(min_buf, chunk_size * 4)
    )
    recorder.startRecording()
    audio_data = bytearray(chunk_size)

    try:
        while True:
            bytes_read = recorder.read(audio_data, 0, chunk_size)
            if bytes_read > 0:
                loud_audio = boost_volume(bytes(audio_data[:bytes_read]), gain=2.5)
                sock.sendto(loud_audio, (tv_ip, tv_port))
    except Exception as e:
        print("Error stream HP:", e)
    finally:
        recorder.stop()
        recorder.release()
        sock.close()
        if wake_lock.isHeld():
            wake_lock.release()
        if wifi_lock.isHeld():
            wifi_lock.release()

if __name__ == '__main__':
    start_mic_stream()
