import socket
import json
import os
from jnius import autoclass

PythonService = autoclass('org.kivy.android.PythonService')
Context = autoclass('android.content.Context')
AudioRecord = autoclass('android.media.AudioRecord')
AudioFormat = autoclass('android.media.AudioFormat')
MediaRecorderAudioSource = autoclass('android.media.MediaRecorder$AudioSource')
PowerManager = autoclass('android.os.PowerManager')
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
        .setContentTitle("Mic WiFi HP Aktif") \
        .setContentText("Mengirim suara ke TV di latar belakang...") \
        .setSmallIcon(icon_id) \
        .setOngoing(True) \
        .build()

    service.startForeground(2, notification)

    power_manager = service.getSystemService(Context.POWER_SERVICE)
    wake_lock = power_manager.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "MicHP::StreamWakeLock")
    wake_lock.acquire()
    return wake_lock

def start_mic_stream():
    service = PythonService.mService
    wake_lock = keep_mic_alive(service)

    # Baca IP TV yang disimpan oleh main.py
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

    # Kualitas CD (44.1kHz) agar karakter suara asli tidak berubah
    sample_rate = 44100
    channel_in = AudioFormat.CHANNEL_IN_MONO
    encoding = AudioFormat.ENCODING_PCM_16BIT
    min_buf = AudioRecord.getMinBufferSize(sample_rate, channel_in, encoding)
    chunk_size = 2048  # ~23 milidetik per paket (jernih & latensi rendah)

    # Gunakan UNPROCESSED (9) jika didukung HP agar suara asli tanpa filter robot
    audio_source = 9 if BuildVersion.SDK_INT >= 24 else MediaRecorderAudioSource.MIC
    recorder = AudioRecord(
        audio_source,
        sample_rate, channel_in, encoding, max(min_buf, chunk_size * 2)
    )

    # Fallback ke MIC standar jika sensor HP tidak mendukung UNPROCESSED
    if recorder.getState() != AudioRecord.STATE_INITIALIZED:
        recorder.release()
        recorder = AudioRecord(
            MediaRecorderAudioSource.MIC,
            sample_rate, channel_in, encoding, max(min_buf, chunk_size * 2)
        )

    recorder.startRecording()
    audio_data = bytearray(chunk_size)

    try:
        while True:
            bytes_read = recorder.read(audio_data, 0, chunk_size)
            if bytes_read > 0:
                sock.sendto(bytes(audio_data[:bytes_read]), (tv_ip, tv_port))
    except Exception as e:
        print("Error stream HP:", e)
    finally:
        recorder.stop()
        recorder.release()
        sock.close()
        if wake_lock.isHeld():
            wake_lock.release()

if __name__ == '__main__':
    start_mic_stream()
