"""Hedef tabanlı robot süpürge. Yalnızca Python standart kütüphanesi kullanılır."""
import csv
import json
import math
import random
import time
from collections import deque
from pathlib import Path


class RobotModel:
    """Ortam ve ajan mantığı; arayüzden bağımsız çalışır.

    Tam gözlemlenebilir ortam: ajan bütün odaların durumunu bilir.
    BFS, en yakın kirli odaya en kısa hareket yolunu bulur.
    Bütün temizlik turunun küresel optimum olduğu iddia edilmez.
    """

    def __init__(self, n, columns=None, seed=42, mode='rastgele'):
        if type(n) is not int or not 1 <= n <= 400:
            raise ValueError('Oda sayısı 1 ile 400 arasında bir tam sayı olmalı.')
        self.n = n
        self.columns = columns if columns is not None else math.ceil(math.sqrt(n))
        if type(self.columns) is not int or not 1 <= self.columns <= n:
            raise ValueError('Sütun sayısı 1 ile oda sayısı arasında olmalı.')
        if mode not in ('rastgele', 'kirli', 'temiz'):
            raise ValueError('Geçersiz başlangıç türü.')
        rng = random.Random(seed)
        self.dirty = [rng.choice([True, False]) if mode == 'rastgele'
                      else mode == 'kirli' for _ in range(n)]
        self.initial = self.dirty.copy()
        self.pos = 0
        self.moves = 0
        self.cleaned = 0
        self.plan = deque()
        self.target = None
        self.logs = []
        self.planning_seconds = 0.0
        self.record('BAŞLANGIÇ', None, self.snapshot(), 'Ortam oluşturuldu.')

    def snapshot(self):
        return {'oda': self.pos + 1,
                'odalar': ['kirli' if x else 'temiz' for x in self.dirty]}

    def record(self, action, before, after, note):
        event = {'sira': len(self.logs), 'eylem': action, 'once': before,
                 'sonra': after, 'hedef_oda': None if self.target is None else self.target + 1,
                 'aciklama': note}
        self.logs.append(event)
        return event

    @property
    def done(self):
        return not any(self.dirty)

    def neighbors(self, pos):
        row, col = divmod(pos, self.columns)
        for dr, dc, action in [(-1, 0, 'YUKARI'), (1, 0, 'AŞAĞI'),
                               (0, 1, 'SAĞ'), (0, -1, 'SOL')]:
            rr, cc = row + dr, col + dc
            dest = rr * self.columns + cc
            if rr >= 0 and 0 <= cc < self.columns and 0 <= dest < self.n:
                yield dest, action

    def make_plan(self):
        """BFS: eşit maliyetli dört yönlü hareketlerle kirli oda ara."""
        started = time.perf_counter()
        queue = deque([self.pos])
        parent = {self.pos: None}
        target = None
        while queue:
            current = queue.popleft()
            if self.dirty[current]:
                target = current
                break
            for dest, action in self.neighbors(current):
                if dest not in parent:
                    parent[dest] = (current, action)
                    queue.append(dest)
        self.plan.clear()
        self.target = target
        if target is not None:
            current = target
            route = []
            while current != self.pos:
                previous, action = parent[current]
                route.append((current, action))
                current = previous
            self.plan.extend(reversed(route))
        self.planning_seconds += time.perf_counter() - started

    def toggle(self, room):
        """Çalıştırmadan önce elle örnek ortam kurmaya izin verir."""
        if self.moves or self.cleaned:
            raise ValueError('Düzenlemek için yeni ortam oluşturun.')
        before = self.snapshot()
        self.dirty[room] = not self.dirty[room]
        self.initial = self.dirty.copy()
        self.plan.clear()
        self.target = None
        return self.record('DÜZENLEME', before, self.snapshot(),
                           f'{room + 1}. odanın başlangıç durumu değiştirildi.')

    def step(self):
        if self.done:
            return None
        before = self.snapshot()
        if self.dirty[self.pos]:
            self.dirty[self.pos] = False
            self.cleaned += 1
            self.plan.clear()
            self.target = self.pos
            event = self.record('OTOMATİK TEMİZLİK', before, self.snapshot(),
                                f'{self.pos + 1}. oda: kirli → temiz.')
            self.target = None
            return event
        if not self.plan:
            self.make_plan()
        if not self.plan:
            raise RuntimeError('Kirli oda var ancak yol bulunamadı.')
        dest, action = self.plan.popleft()
        self.pos = dest
        self.moves += 1
        return self.record(action, before, self.snapshot(),
                           f'{before["oda"]}. odadan {dest + 1}. odaya hareket.')

    def summary(self):
        return {'oda_sayisi': self.n, 'sutun_sayisi': self.columns,
                'baslangicta_kirli': sum(self.initial), 'temizlenen': self.cleaned,
                'kalan_kirli': sum(self.dirty), 'hareket_sayisi': self.moves,
                'toplam_islem': self.moves + self.cleaned,
                'hedef_tamamlandi': self.done,
                'planlama_suresi_saniye': self.planning_seconds,
                'yonerge_hesabi_4_n_2': 4 * self.n * 2,
                'tam_ortam_durum_sayisi_n_2_ussu_n': self.n * 2 ** self.n}

    def export(self, path):
        path = Path(path)
        if path.suffix.lower() == '.csv':
            with path.open('w', encoding='utf-8-sig', newline='') as file:
                writer = csv.DictWriter(file, fieldnames=['sira', 'eylem', 'once', 'sonra',
                                                          'hedef_oda', 'aciklama'])
                writer.writeheader()
                for event in self.logs:
                    writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, dict)
                                     else v for k, v in event.items()})
        else:
            path.write_text(json.dumps({'ozet': self.summary(), 'kayitlar': self.logs},
                                       ensure_ascii=False, indent=2), encoding='utf-8')


class RobotApp:
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.root = root
        self.root.title('Robot Süpürge | Hedef Tabanlı Ajan')
        self.root.geometry('1100x780')
        self.root.minsize(880, 640)
        self.root.configure(bg='#eef2f6')
        self.running = False
        self.job = None
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TButton', padding=7)
        style.configure('TLabel', font=('Segoe UI', 10))
        main = ttk.Frame(root, padding=18)
        main.pack(fill='both', expand=True)
        ttk.Label(main, text='ROBOT SÜPÜRGE', font=('Segoe UI', 22, 'bold')).pack(anchor='w')
        ttk.Label(main, text='Hedef: bütün odaları temizle  •  Yöntem: BFS ile kirli odaya yol planlama').pack(anchor='w', pady=(0, 12))
        settings = ttk.Frame(main)
        settings.pack(fill='x')
        self.n_var = tk.StringVar(value='12')
        self.seed_var = tk.StringVar(value='42')
        self.mode_var = tk.StringVar(value='rastgele')
        for label, var, width in [('Oda sayısı (1–400)', self.n_var, 7),
                                   ('Rastgelelik tohumu', self.seed_var, 8)]:
            ttk.Label(settings, text=label).pack(side='left', padx=(0, 6))
            ttk.Entry(settings, textvariable=var, width=width).pack(side='left', padx=(0, 16))
        ttk.Combobox(settings, textvariable=self.mode_var, state='readonly', width=11,
                     values=('rastgele', 'kirli', 'temiz')).pack(side='left', padx=(0, 12))
        ttk.Button(settings, text='Yeni ortam', command=self.new_world).pack(side='left')
        controls = ttk.Frame(main)
        controls.pack(fill='x', pady=12)
        self.start_btn = ttk.Button(controls, text='Başlat', command=self.start)
        self.start_btn.pack(side='left')
        ttk.Button(controls, text='Duraklat', command=self.pause).pack(side='left', padx=6)
        self.step_btn = ttk.Button(controls, text='Tek adım', command=self.single_step)
        self.step_btn.pack(side='left')
        ttk.Button(controls, text='Kayıtları kaydet', command=self.save_logs).pack(side='left', padx=6)
        ttk.Label(controls, text='Adım aralığı (ms)').pack(side='left', padx=(18, 5))
        self.delay = tk.IntVar(value=350)
        tk.Scale(controls, from_=50, to=1000, resolution=50, variable=self.delay,
                 orient='horizontal', length=180, showvalue=True).pack(side='left')
        self.stats = tk.StringVar()
        ttk.Label(main, textvariable=self.stats, font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(0, 8))
        board = ttk.Frame(main)
        board.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(board, bg='#ffffff', highlightthickness=0, height=300)
        scroll = ttk.Scrollbar(board, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda e: self.draw())
        self.canvas.bind('<Button-1>', self.click_room)
        ttk.Label(main, text='Turuncu: kirli  |  Yeşil: temiz  |  R: robot  |  Mavi çerçeve: hedef oda\n'
                  'Başlatmadan önce odalara tıklayarak durumlarını değiştirebilirsin.').pack(anchor='w', pady=6)
        self.status = tk.StringVar()
        ttk.Label(main, textvariable=self.status).pack(anchor='w')
        self.log_box = tk.Text(main, height=7, wrap='word', font=('Consolas', 10), state='disabled')
        self.log_box.pack(fill='x', pady=(6, 0))
        self.new_world()
        self.root.protocol('WM_DELETE_WINDOW', self.close)

    def new_world(self):
        from tkinter import messagebox
        try:
            n = int(self.n_var.get())
            seed = int(self.seed_var.get())
            # Seçilen tür, aynı tohumla karşılaştırılabilir bir ortam üretir.
            model = RobotModel(n, seed=seed, mode=self.mode_var.get())
        except ValueError as error:
            messagebox.showerror('Girişi kontrol et', str(error))
            return
        self.pause()
        self.model = model
        self.log_box.configure(state='normal')
        self.log_box.delete('1.0', 'end')
        self.log_box.configure(state='disabled')
        self.append_log(model.logs[0])
        self.status.set('Hazır. Odaları düzenle veya Başlat düğmesine bas.')
        self.refresh()

    def append_log(self, event):
        self.log_box.configure(state='normal')
        self.log_box.insert('end', f'{event["sira"]:03d} | {event["eylem"]} | {event["aciklama"]}\n')
        self.log_box.see('end')
        self.log_box.configure(state='disabled')

    def draw(self):
        if not hasattr(self, 'model'):
            return
        c = self.canvas
        c.delete('all')
        self.cell = min(100, max(30, (c.winfo_width() - 24) // self.model.columns))
        size = self.cell
        for i, dirty in enumerate(self.model.dirty):
            row, col = divmod(i, self.model.columns)
            x, y = 12 + col * size, 12 + row * size
            c.create_rectangle(x + 3, y + 3, x + size - 3, y + size - 3,
                               fill='#ffdab0' if dirty else '#c8efdf',
                               outline='#2563eb' if i == self.model.target else '#ffffff', width=3)
            if size >= 55:
                c.create_text(x + size / 2, y + 16, text=f'Oda {i + 1}', font=('Segoe UI', 10))
                c.create_text(x + size / 2, y + size - 15,
                              text='kirli' if dirty else 'temiz', font=('Segoe UI', 9))
            else:
                c.create_text(x + size / 2, y + 10, text=str(i + 1), font=('Segoe UI', 8))
            if i == self.model.pos:
                cy = y + size * .54
                radius = max(6, min(13, size * .18))
                c.create_oval(x + size / 2 - radius, cy - radius,
                              x + size / 2 + radius, cy + radius, fill='#15304d', outline='')
                c.create_text(x + size / 2, cy, text='R', fill='white', font=('Segoe UI', 9, 'bold'))
        c.configure(scrollregion=(0, 0, self.model.columns * size + 24,
                                   math.ceil(self.model.n / self.model.columns) * size + 24))

    def refresh(self):
        m = self.model
        self.stats.set(f'Hareket: {m.moves}    Temizlenen: {m.cleaned}    Kalan kirli: {sum(m.dirty)}'
                       f'    Toplam işlem: {m.moves + m.cleaned}')
        self.start_btn.configure(state='disabled' if self.running or m.done else 'normal')
        self.step_btn.configure(state='disabled' if self.running or m.done else 'normal')
        if m.done:
            self.status.set('HEDEF TAMAMLANDI — bütün odalar temiz. Robot durdu.')
        self.draw()

    def click_room(self, event):
        if self.running or self.model.moves or self.model.cleaned:
            return
        col = int((self.canvas.canvasx(event.x) - 12) // self.cell)
        row = int((self.canvas.canvasy(event.y) - 12) // self.cell)
        i = row * self.model.columns + col
        if row >= 0 and 0 <= col < self.model.columns and 0 <= i < self.model.n:
            self.append_log(self.model.toggle(i))
            self.status.set('Başlangıç düzenlendi. Başlat veya Tek adım ile devam et.')
            self.refresh()

    def start(self):
        if self.running or self.model.done:
            return
        self.running = True
        self.status.set('Çalışıyor: kirli odalara yol planlanıyor.')
        self.tick()

    def tick(self):
        self.job = None
        if not self.running:
            return
        event = self.model.step()
        if event:
            self.append_log(event)
        if self.model.done:
            self.running = False
        self.refresh()
        if self.running:
            self.job = self.root.after(self.delay.get(), self.tick)

    def pause(self):
        self.running = False
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None
        if hasattr(self, 'model'):
            self.status.set('Duraklatıldı. Başlat ile sürdürebilirsin.')
            self.refresh()

    def single_step(self):
        if self.running:
            return
        event = self.model.step()
        if event:
            self.append_log(event)
            self.status.set(event['aciklama'])
        self.refresh()

    def save_logs(self):
        from tkinter import filedialog, messagebox
        path = filedialog.asksaveasfilename(title='İşlem kayıtlarını kaydet',
                    defaultextension='.json', initialfile='robot_kayitlari.json',
                    filetypes=[('Özet ve tam kayıt (JSON)', '*.json'), ('İşlem tablosu (CSV)', '*.csv')])
        if path:
            try:
                self.model.export(path)
                messagebox.showinfo('Kaydedildi', 'İşlem kayıtları kaydedildi.')
            except OSError as error:
                messagebox.showerror('Kaydedilemedi', str(error))

    def close(self):
        self.pause()
        self.root.destroy()


def main():
    import tkinter as tk
    root = tk.Tk()
    RobotApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
