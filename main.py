import json
import os
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.utils import platform
from jnius import autoclass

if platform == 'android':
    from android.permissions import request_permissions, Permission

class MicHPApp(App):
    def build(self):
        self.is_streaming = False
        if platform == 'android':
            request_permissions([
                Permission.RECORD_AUDIO,
                Permission.INTERNET,
                Permission.FOREGROUND_SERVICE,
                Permission.WAKE_LOCK
            ])

        layout = BoxLayout(orientation='vertical', padding=30, spacing=20)
        
        layout.add_widget(Label(text='Masukkan IP Android TV:', font_size='20sp', size_hint_y=0.2))
        self.ip_input = TextInput(text='10.55.24.151', multiline=False, font_size='24sp', size_hint_y=0.2)
        layout.add_widget(self.ip_input)

        self.btn_toggle = Button(text='MULAI BICARA (BACKGROUND)', font_size='22sp', size_hint_y=0.4)
        self.btn_toggle.bind(on_press=self.toggle_stream)
        layout.add_widget(self.btn_toggle)

        self.status_label = Label(text='Status: Siap (44.1kHz HD Audio)', font_size='18sp', size_hint_y=0.2)
        layout.add_widget(self.status_label)
        return layout

    def toggle_stream(self, instance):
        if platform != 'android':
            return

        mActivity = autoclass('org.kivy.android.PythonActivity').mActivity
        ServiceClass = autoclass('org.micwifihp.micwifihp.ServiceMicservice')

        if not self.is_streaming:
            # Simpan IP TV agar bisa dibaca oleh background service
            tv_ip = self.ip_input.text.strip()
            config_path = os.path.join(mActivity.getFilesDir().getAbsolutePath(), 'config.json')
            with open(config_path, 'w') as f:
                json.dump({'tv_ip': tv_ip}, f)

            ServiceClass.start(mActivity, '')
            self.is_streaming = True
            self.btn_toggle.text = 'BERHENTI'
            self.btn_toggle.background_color = (0.8, 0.2, 0.2, 1)
            self.status_label.text = f'AKTIF di Latar Belakang -> {tv_ip}\n(Aman jika layar HP dimatikan)'
        else:
            ServiceClass.stop(mActivity)
            self.is_streaming = False
            self.btn_toggle.text = 'MULAI BICARA (BACKGROUND)'
            self.btn_toggle.background_color = (0.2, 0.6, 0.3, 1)
            self.status_label.text = 'Status: Berhenti'

if __name__ == '__main__':
    MicHPApp().run()
