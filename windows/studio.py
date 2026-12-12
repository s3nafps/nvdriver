"""RTX desktop companion. See README.md for OBS setup."""
import csv
import json
import os
import queue
import subprocess
import threading
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import ttk

import monitor

HOME = Path.home() / 'RTX2060'
HOME.mkdir(exist_ok=True)
PROFILES = HOME / 'profiles.json'
GAMES = {
    'CS2': ('730', 'Enable Reflex. Keep player shadows visible. Start with 2x MSAA and low particles.'),
    'R6': ('359550', 'Start with 100% render scale, medium shadows and low reflections. Enable Reflex if available.'),
    'PUBG': ('578080', 'Start with medium textures, low effects and very low foliage. Disable motion blur.'),
}
events = queue.Queue()
stop = threading.Event()


def sample():
    proc = None
    try:
        args = [str(monitor.find_smi()), '-i', '0', '--query-gpu=' + ','.join(monitor.QUERY),
                '--format=csv,noheader,nounits', '-l', '1']
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        while not stop.is_set():
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError('GPU query ended. Check the NVIDIA driver and reopen.')
            events.put(('gpu', (datetime.now().astimezone(), *monitor.parse(line))))
    except Exception as exc:
        events.put(('error', str(exc)))
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait()


def obs_request(method, secret):
    try:
        import obsws_python as obs
        client = obs.ReqClient(host='127.0.0.1', port=4455, password=secret, timeout=4)
        try:
            if method:
                getattr(client, method)()
            recording = client.get_record_status().output_active
            replay = client.get_replay_buffer_status().output_active
            events.put(('obs', f'Recording {"on" if recording else "off"}   /   Replay {"on" if replay else "off"}'))
        finally:
            client.disconnect()
    except ImportError:
        events.put(('obs', 'Install obsws-python to enable OBS controls.'))
    except Exception as exc:
        events.put(('obs', f'{type(exc).__name__} • Check OBS, password and replay settings. Refresh status before retrying.'))


class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('RTX 2060  /  Gaming studio')
        self.configure(bg='#10171c', padx=22, pady=16)
        self.log = None
        self.profiles = {}
        if PROFILES.exists():
            self.profiles = json.loads(PROFILES.read_text(encoding='utf8'))
        self.label(self, '1080P    /    180 HZ                                     GPU  01', 10, '#aff578')
        self.device = self.label(self, 'Reading NVIDIA telemetry…', 18)
        self.metrics = []
        for names in [('GPU %', 'NVENC %', 'Used MiB', 'Total MiB'), ('Temp °C', 'Power W', 'Clock MHz')]:
            row = self.row()
            for name in names:
                panel = tk.Frame(row, bg='#203039', padx=12, pady=6)
                panel.pack(side='left', fill='x', expand=True, padx=3)
                self.label(panel, name, 10)
                self.metrics.append(self.label(panel, '—', 16, '#aff578'))
        row = self.row()
        self.game = ttk.Combobox(row, values=list(GAMES), state='readonly', width=10)
        self.game.current(0)
        self.game.pack(side='left')
        self.game.bind('<<ComboboxSelected>>', self.select)
        self.button(row, 'Launch via Steam', self.launch)
        self.button(row, 'Compare FPS', lambda: webbrowser.open(Path(__file__).with_name('benchmark.html').resolve().as_uri()))
        self.button(row, 'Open logs', lambda: os.startfile(HOME))
        self.tip = self.label(self, '')
        self.label(self, 'My settings and FPS cap  /  reference only', 10, '#aff578')
        row = self.row()
        self.notes = ttk.Entry(row, width=60)
        self.notes.pack(side='left', expand=True, fill='x')
        self.button(row, 'Save profile', self.save)
        self.select()
        row = self.row()
        self.mode = ttk.Combobox(row, values=['off', 'nvenc'], state='readonly', width=9)
        self.mode.current(0)
        self.mode.pack(side='left')
        self.button(row, 'Start / stop CSV', self.toggle)
        self.log_status = self.label(self, 'Choose a recording label before logging.')
        self.label(self, 'OBS STUDIO    /    LOCAL WEBSOCKET', 10, '#aff578')
        row = self.row()
        ttk.Label(row, text='Password').pack(side='left')
        self.password = ttk.Entry(row, show='*', width=28)
        self.password.pack(side='left', padx=6)
        self.controls = []
        for title, method in [('Refresh', None), ('Record', 'start_record'), ('Stop recording', 'stop_record'),
                              ('Start replay', 'start_replay_buffer'), ('Save clip', 'save_replay_buffer'),
                              ('Stop replay', 'stop_replay_buffer')]:
            if title == 'Start replay':
                row = self.row()
            self.controls.append(self.button(row, title, lambda m=method: self.request(m)))
        self.status = self.label(self, 'OBS uses its current encoder and scene. Refresh to read status.')
        self.protocol('WM_DELETE_WINDOW', self.close)
        threading.Thread(target=sample, daemon=True).start()
        self.after(150, self.drain)

    def row(self):
        row = tk.Frame(self, bg=self['bg'])
        row.pack(fill='x', pady=6)
        return row

    def label(self, parent, text, size=10, color='#edf4fc'):
        widget = tk.Label(parent, text=text, bg=parent['bg'], fg=color, anchor='w',
                          justify='left', wraplength=650, font=('Segoe UI', size))
        widget.pack(fill='x', pady=2)
        return widget

    def button(self, row, title, command):
        widget = ttk.Button(row, text=title, command=command)
        widget.pack(side='left', padx=4)
        return widget

    def select(self, event=None):
        game = self.game.get()
        self.tip.config(text=GAMES[game][1])
        self.notes.delete(0, 'end')
        self.notes.insert(0, self.profiles.get(game, ''))

    def save(self):
        self.profiles[self.game.get()] = self.notes.get()
        tmp = PROFILES.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.profiles), encoding='utf8')
        tmp.replace(PROFILES)

    def launch(self):
        os.startfile('steam://rungameid/' + GAMES[self.game.get()][0])

    def toggle(self):
        if self.log:
            self.log.close()
            self.log = None
            self.log_status.config(text='CSV closed.')
        else:
            stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            path = HOME / f'{self.game.get()}-{self.mode.get()}-{stamp}.csv'
            self.log = path.open('x', newline='', encoding='utf8')
            self.writer = csv.writer(self.log)
            self.writer.writerow(monitor.HEADER)
            self.log_status.config(text='Logging ' + path.name)
        for widget in (self.game, self.mode):
            widget.config(state='disabled' if self.log else 'readonly')

    def request(self, method):
        for button in self.controls:
            button.config(state='disabled')
        self.status.config(text='Contacting OBS…')
        threading.Thread(target=obs_request, args=(method, self.password.get()), daemon=True).start()

    def drain(self):
        self.after(150, self.drain)
        while not events.empty():
            kind, data = events.get_nowait()
            if kind == 'obs':
                self.status.config(text=data)
                for button in self.controls:
                    button.config(state='normal')
            elif kind == 'error':
                self.device.config(text=data)
                if self.log:
                    self.toggle()
            else:
                when, name, values = data
                self.device.config(text=name)
                for widget, value in zip(self.metrics, values):
                    widget.config(text='—' if value is None else f'{value:g}')
                if self.log:
                    try:
                        self.writer.writerow([when.isoformat(timespec='milliseconds'), name, *values])
                        self.log.flush()
                    except OSError as exc:
                        self.toggle()
                        self.log_status.config(text=str(exc))

    def close(self):
        stop.set()
        if self.log:
            self.log.close()
        self.destroy()


if __name__ == '__main__':
    Studio().mainloop()
