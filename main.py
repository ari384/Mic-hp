import socket
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.utils import platform
from jnius import autoclass

if platform == 'android':
    from android.permissions import request_permissions, Permission
    AudioRecord = autoclass('android.media.AudioRecord')
    AudioFormat = autoclass('android.media.AudioFormat')
    MediaRecorderAudioSource = autoclass('android.media.MediaRecorder$AudioSource')

class MicHPApp(App):
    def build(self):
        self.is_streaming = False
        if platform == 'android':
            request_permissions([Permission.RECORD_AUDIO, Permission.INTERNET])

        layout = BoxLayout(orientation='vertical', padding=30, spacing=20)
        
        layout.add_widget(Label(text='Masukkan IP Android TV:', font_size='20sp', size_hint_y=0.2))
        self.ip_input = TextInput(text='10.55.24.151', multiline=False, font_size='24sp', size_hint_y=0.2)
        layout.add_widget(self.ip_input)

        self.btn_toggle = Button(text='MULAI BICARA KE TV', font_size='24sp', size_hint_y=0.4)
        self.btn_toggle.bind(on_press=self.toggle_stream)
        layout.add_widget(self.btn_toggle)

        self.status_label = Label(text='Status: Siap', font_size='18sp', size_hint_y=0.2)
        layout.add_widget(self.status_label)
        return layout

    def toggle_stream(self, instance):
        if not self.is_streaming:
            self.is_streaming = True
            self.btn_toggle.text = 'BERHENTI'
            self.status_label.text = f'Mengirim suara ke {self.ip_input.text}...'
            threading.Thread(target=self.stream_audio, daemon=True).start()
        else:
            self.is_streaming = False
            self.btn_toggle.text = 'MULAI BICARA KE TV'
            self.status_label.text = 'Status: Berhenti'

    def stream_audio(self):
        tv_ip = self.ip_input.text.strip()
        tv_port = 5005
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        sample_rate = 24000
        channel_in = AudioFormat.CHANNEL_IN_MONO
        encoding = AudioFormat.ENCODING_PCM_16BIT
        min_buf = AudioRecord.getMinBufferSize(sample_rate, channel_in, encoding)
        chunk_size = 1024  # Kirim per 1024 byte (~21 milidetik) agar tidak delay

        recorder = AudioRecord(
            MediaRecorderAudioSource.VOICE_RECOGNITION,
            sample_rate, channel_in, encoding, max(min_buf, chunk_size * 2)
        )
        recorder.startRecording()
        audio_data = bytearray(chunk_size)

        try:
            while self.is_streaming:
                bytes_read = recorder.read(audio_data, 0, chunk_size)
                if bytes_read > 0:
                    sock.sendto(bytes(audio_data[:bytes_read]), (tv_ip, tv_port))
        except Exception as e:
            print("Error streaming:", e)
        finally:
            recorder.stop()
            recorder.release()
            sock.close()

if __name__ == '__main__':
    MicHPApp().run()
