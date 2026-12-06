"""Yapay Zekâya Giriş - 3. Proje: Arama Algoritmaları

Gereksinimler: Python 3.10+ (Tkinter standart Python kurulumunda gelir).
Çalıştırma: python Arama_Algoritmalari_Proje.py

UCS, IDS, BDS, A*, SMA* ve RBFS algoritmalarını aynı maliyetli graf üzerinde
çalıştırır. Arama izleri algoritma çalışırken kaydedilir; ekrandaki animasyon
beklemeleri ölçülen algoritma süresine dahil edilmez.
"""

from __future__ import annotations

import heapq
import math
import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk
from typing import Optional


# Kenarlar çift yönlüdür. Değerler gerçek yol maliyetleridir.
GRAPH = {
    "S": {"A": 2, "B": 4},
    "A": {"S": 2, "C": 2, "D": 5},
    "B": {"S": 4, "D": 1, "E": 3},
    "C": {"A": 2, "D": 1, "F": 4},
    "D": {"A": 5, "B": 1, "C": 1, "F": 2, "G": 5},
    "E": {"B": 3, "G": 2, "T": 10},
    "F": {"C": 4, "D": 2, "H": 3},
    "G": {"D": 5, "E": 2, "H": 2},
    "H": {"F": 3, "G": 2, "T": 3},
    "T": {"E": 10, "H": 3},
}
HEURISTIC = {"S": 9, "A": 8, "B": 8, "C": 7, "D": 6,
             "E": 5, "F": 5, "G": 3, "H": 3, "T": 0}
POSITIONS = {
    "S": (70, 210), "A": (205, 105), "B": (205, 315),
    "C": (365, 65), "D": (365, 205), "E": (365, 355),
    "F": (535, 105), "G": (535, 300), "H": (690, 205), "T": (825, 205),
}
ALGORITHMS = ("UCS", "IDS", "BDS", "A*", "SMA*", "RBFS")


@dataclass
class Step:
    selected: Optional[str]
    expanded: tuple[str, ...]
    fringe: tuple[str, ...]
    note: str
    fringe_other: tuple[str, ...] = ()
    stack: tuple[str, ...] = ()


@dataclass
class SearchResult:
    name: str
    path: list[str]
    cost: float
    elapsed: float
    steps: list[Step]
    found: bool


def path_cost(path: list[str]) -> float:
    return sum(GRAPH[a][b] for a, b in zip(path, path[1:]))


def _chain(parent: dict[str, Optional[str]], node: str) -> list[str]:
    result = []
    while node is not None:
        result.append(node)
        node = parent[node]
    return list(reversed(result))


def run_ucs(source: str, target: str) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    frontier = [(0, 0, source)]
    counter = 1
    parent: dict[str, Optional[str]] = {source: None}
    best = {source: 0.0}
    closed = set()
    while frontier:
        g, _, node = heapq.heappop(frontier)
        if node in closed or g != best.get(node):
            continue
        closed.add(node)
        if node == target:
            steps.append(Step(node, (), tuple(f"{n}(g={v:g})" for v, _, n in sorted(frontier)),
                              f"Hedef {target} seçildi."))
            path = _chain(parent, node)
            return SearchResult("UCS", path, g, time.perf_counter() - start, steps, True)
        children = []
        for nxt, cost in GRAPH[node].items():
            new_g = g + cost
            if nxt not in closed and new_g < best.get(nxt, math.inf):
                best[nxt] = new_g
                parent[nxt] = node
                heapq.heappush(frontier, (new_g, counter, nxt))
                counter += 1
                children.append(nxt)
        snap = tuple(f"{n}(g={v:g})" for v, _, n in sorted(frontier))
        steps.append(Step(node, tuple(children), snap, f"g({node})={g:g}; en düşük maliyetli düğüm seçildi."))
    return SearchResult("UCS", [], math.inf, time.perf_counter() - start, steps, False)


def run_ids(source: str, target: str) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    found_path: list[str] = []
    max_depth = len(GRAPH) - 1
    for limit in range(max_depth + 1):
        path = [source]
        def visit(node: str, depth: int, pending: tuple[str, ...] = ()) -> bool:
            nonlocal found_path
            if node == target:
                found_path = path.copy()
                steps.append(Step(node, (), pending, f"Hedef bulundu; derinlik sınırı {limit}.", stack=tuple(path)))
                return True
            if depth == limit:
                steps.append(Step(node, (), pending, f"Derinlik sınırı {limit}; bu düğümden daha derine inilmedi.", stack=tuple(path)))
                return False
            children = [n for n in GRAPH[node] if n not in path]
            for index, nxt in enumerate(children):
                waiting = tuple([f"{item}(d={depth + 1})" for item in children[index + 1:]] + list(pending))
                steps.append(Step(node, (nxt,), waiting,
                                  f"Derinlik sınırı {limit}; {nxt} ardılı deneniyor.", stack=tuple(path)))
                path.append(nxt)
                if visit(nxt, depth + 1, waiting):
                    return True
                path.pop()
            return False
        if visit(source, 0):
            return SearchResult("IDS", found_path, path_cost(found_path), time.perf_counter() - start, steps, True)
    return SearchResult("IDS", [], math.inf, time.perf_counter() - start, steps, False)


def run_bds(source: str, target: str) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    if source == target:
        return SearchResult("BDS", [source], 0, time.perf_counter() - start,
                            [Step(source, (), (source,), "Başlangıç hedefle aynı.", (target,))], True)
    front_a, front_b = [source], [target]
    parent_a: dict[str, Optional[str]] = {source: None}
    parent_b: dict[str, Optional[str]] = {target: None}
    seen_a, seen_b = {source}, {target}
    meeting = None
    while front_a and front_b and meeting is None:
        expand_a = len(front_a) <= len(front_b)
        current = front_a if expand_a else front_b
        own, other = (seen_a, seen_b) if expand_a else (seen_b, seen_a)
        parents = parent_a if expand_a else parent_b
        next_front = []
        side = "başlangıç" if expand_a else "hedef"
        while current and meeting is None:
            node = current.pop(0)
            children = []
            for nxt in GRAPH[node]:
                if nxt not in own:
                    own.add(nxt)
                    parents[nxt] = node
                    next_front.append(nxt)
                    children.append(nxt)
                    if nxt in other:
                        meeting = nxt
                        break
            steps.append(Step(node, tuple(children), tuple(next_front + current),
                              f"BDS: {side} yönü genişletiliyor.",
                              tuple(front_b if expand_a else front_a)))
        if expand_a:
            front_a = next_front + current
        else:
            front_b = next_front + current
    if meeting is None:
        return SearchResult("BDS", [], math.inf, time.perf_counter() - start, steps, False)
    left = _chain(parent_a, meeting)
    right = []
    node = parent_b[meeting]
    while node is not None:
        right.append(node)
        node = parent_b[node]
    path = left + right
    steps.append(Step(meeting, (), tuple(front_a), f"İki arama {meeting} düğümünde birleşti.", tuple(front_b)))
    return SearchResult("BDS", path, path_cost(path), time.perf_counter() - start, steps, True)


def run_astar(source: str, target: str) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    queue = [(HEURISTIC[source], 0, source, 0.0)]
    counter = 1
    parent: dict[str, Optional[str]] = {source: None}
    best = {source: 0.0}
    closed = set()
    while queue:
        _, _, node, g = heapq.heappop(queue)
        if node in closed or g != best.get(node):
            continue
        if node == target:
            path = _chain(parent, node)
            steps.append(Step(node, (), tuple(f"{n}(f={f:g}, g={cost:g})" for f, _, n, cost in sorted(queue)),
                              f"Hedef {target} seçildi."))
            return SearchResult("A*", path, g, time.perf_counter() - start, steps, True)
        closed.add(node)
        children = []
        for nxt, edge in GRAPH[node].items():
            ng = g + edge
            if ng < best.get(nxt, math.inf):
                best[nxt] = ng
                parent[nxt] = node
                closed.discard(nxt)
                heapq.heappush(queue, (ng + HEURISTIC[nxt], counter, nxt, ng))
                counter += 1
                children.append(nxt)
        snap = tuple(f"{n}(f={f:g}, g={cost:g})" for f, _, n, cost in sorted(queue))
        steps.append(Step(node, tuple(children), snap,
                          f"f({node})=g+h={g:g}+{HEURISTIC[node]}={g + HEURISTIC[node]:g}."))
    return SearchResult("A*", [], math.inf, time.perf_counter() - start, steps, False)


@dataclass
class SMAItem:
    node: str
    parent: Optional["SMAItem"]
    g: float
    f: float
    serial: int
    children: list["SMAItem"]
    expanded: bool = False
    alive: bool = True


def run_sma(source: str, target: str, memory_limit: int = 32) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    serial = 0
    root = SMAItem(source, None, 0, HEURISTIC[source], serial, [])
    memory = [root]

    def ancestors_of(item: SMAItem) -> set[int]:
        result = set()
        current = item
        while current is not None:
            result.add(current.serial)
            current = current.parent
        return result

    def leaves() -> list[SMAItem]:
        return [item for item in memory
                if item.alive and not any(child.alive for child in item.children)]

    def backup(item: Optional[SMAItem]) -> None:
        while item is not None:
            live_or_forgotten = item.children
            if live_or_forgotten:
                item.f = min(child.f for child in live_or_forgotten)
                for child in live_or_forgotten:
                    child.f = max(child.f, item.f)
            elif item.expanded:
                item.f = math.inf
            item = item.parent

    def forget_worst(exclude: set[int]) -> bool:
        candidates = [leaf for leaf in leaves()
                     if leaf.parent is not None and leaf.serial not in exclude]
        if not candidates:
            return False
        worst = max(candidates, key=lambda item: (item.f, item.g, -item.serial))
        worst.alive = False
        memory.remove(worst)
        if worst.parent is not None:
            backup(worst.parent)
        return True

    while memory:
        choices = leaves()
        if not choices:
            break
        choices.sort(key=lambda item: (item.f, -item.g, item.serial))
        best = choices[0]
        if best.node == target:
            chain = []
            cur = best
            while cur:
                chain.append(cur.node)
                cur = cur.parent
            path = list(reversed(chain))
            steps.append(Step(best.node, (), tuple(f"{n.node}(f={n.f:g})" for n in choices[1:]), "Hedef seçildi."))
            return SearchResult("SMA*", path, best.g, time.perf_counter() - start, steps, True)

        children = []
        restored = None
        if best.expanded:
            forgotten = [child for child in best.children if not child.alive]
            if forgotten:
                restored = min(forgotten, key=lambda child: (child.f, child.serial))
                while len(memory) >= memory_limit:
                    if not forget_worst(ancestors_of(best) | {restored.serial}):
                        break
                restored.alive = True
                memory.append(restored)
                children.append(restored.node)
                action = f"Unutulmuş en iyi alternatif {restored.node} yeniden belleğe alındı."
            else:
                best.f = math.inf
                backup(best.parent)
                action = f"{best.node} için başka alt düğüm kalmadı; maliyeti üst düğüme aktarıldı."
        else:
            best.expanded = True
            ancestors = ancestors_of(best)
            for nxt, edge in GRAPH[best.node].items():
                cur = best
                on_path = False
                while cur is not None:
                    if cur.node == nxt:
                        on_path = True
                        break
                    cur = cur.parent
                if on_path:
                    continue
                serial += 1
                ng = best.g + edge
                item = SMAItem(nxt, best, ng, max(best.f, ng + HEURISTIC[nxt]), serial, [])
                best.children.append(item)
                while len(memory) >= memory_limit:
                    if not forget_worst(ancestors):
                        break
                memory.append(item)
                children.append(nxt)
            if not children:
                best.f = math.inf
                backup(best.parent)
            action = f"SMA*: f=max(parent f, g+h); bellek sınırı {memory_limit} arama düğümü."
        frontier = sorted(leaves(), key=lambda item: (item.f, item.serial))
        steps.append(Step(best.node, tuple(children),
                          tuple(f"{n.node}(f={n.f:g}, g={n.g:g})" for n in frontier), action))
        if serial > 5000:
            break
    return SearchResult("SMA*", [], math.inf, time.perf_counter() - start, steps, False)


def run_rbfs(source: str, target: str) -> SearchResult:
    start = time.perf_counter()
    steps: list[Step] = []
    counter = 0
    solution: list[str] = []

    def recurse(node: str, path: list[str], g: float, f_limit: float,
                node_f: float, stack: list[str]) -> tuple[bool, float]:
        nonlocal counter, solution
        if node == target:
            solution = path.copy()
            steps.append(Step(node, (), (), "Hedef bulundu.", stack=tuple(stack)))
            return True, node_f
        children = []
        for nxt, edge in GRAPH[node].items():
            if nxt not in path:
                ng = g + edge
                children.append([nxt, ng, max(node_f, ng + HEURISTIC[nxt]), counter])
                counter += 1
        if not children:
            return False, math.inf
        while children:
            children.sort(key=lambda item: (item[2], item[3]))
            best = children[0]
            alternative = children[1][2] if len(children) > 1 else math.inf
            snapshot = [f"{item[0]}(f={item[2]:g})" for item in children]
            steps.append(Step(node, tuple(item[0] for item in children), tuple(snapshot),
                              f"RBFS: en iyi f={best[2]:g}; alternatif f={alternative:g}; sınır={f_limit:g}.",
                              stack=tuple(stack + [node])))
            if best[2] > f_limit:
                return False, best[2]
            ok, backed = recurse(best[0], path + [best[0]], best[1], min(f_limit, alternative), best[2], stack + [node])
            best[2] = backed
            if ok:
                return True, backed
        return False, math.inf

    found, _ = recurse(source, [source], 0, math.inf, HEURISTIC[source], [])
    return SearchResult("RBFS", solution, path_cost(solution) if found else math.inf,
                        time.perf_counter() - start, steps, found)


RUNNERS = {"UCS": run_ucs, "IDS": run_ids, "BDS": run_bds,
           "A*": run_astar, "SMA*": run_sma, "RBFS": run_rbfs}


class SearchApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Arama Algoritmaları | Yapay Zekâya Giriş - Proje 3")
        self.root.geometry("1260x820")
        self.root.minsize(1000, 680)
        self.results: dict[str, SearchResult] = {}
        self.current: Optional[SearchResult] = None
        self.step_index = 0
        self.after_id = None
        self.playing = False
        self.source = tk.StringVar(value="S")
        self.target = tk.StringVar(value="T")
        self.algorithm = tk.StringVar(value="UCS")
        self.delay = tk.IntVar(value=650)
        self.status = tk.StringVar(value="Başlangıç ve hedefi seçip algoritmayı çalıştırın.")
        self._build_ui()
        self._draw_graph()

    def _build_ui(self):
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Sub.TLabel", font=("Segoe UI", 9))
        top = ttk.Frame(self.root, padding=(12, 10))
        top.pack(fill="x")
        ttk.Label(top, text="Arama Algoritmaları", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="UCS · IDS · BDS · A* · SMA* · RBFS", style="Sub.TLabel").pack(side="left", padx=18)

        controls = ttk.LabelFrame(self.root, text="Arama ayarları", padding=8)
        controls.pack(fill="x", padx=12, pady=(0, 8))
        ttk.Label(controls, text="Başlangıç:").pack(side="left")
        ttk.Combobox(controls, textvariable=self.source, values=list(GRAPH), width=5, state="readonly").pack(side="left", padx=(5, 14))
        ttk.Label(controls, text="Hedef:").pack(side="left")
        ttk.Combobox(controls, textvariable=self.target, values=["T"], width=5, state="readonly").pack(side="left", padx=(5, 14))
        ttk.Label(controls, text="Algoritma:").pack(side="left")
        ttk.Combobox(controls, textvariable=self.algorithm, values=ALGORITHMS, width=8, state="readonly").pack(side="left", padx=(5, 14))
        ttk.Button(controls, text="Adımları hazırla", command=self.prepare).pack(side="left", padx=3)
        ttk.Button(controls, text="◀ Önceki", command=self.previous).pack(side="left", padx=3)
        ttk.Button(controls, text="Sonraki ▶", command=self.next_step).pack(side="left", padx=3)
        self.play_button = ttk.Button(controls, text="▶ Oynat", command=self.toggle_play)
        self.play_button.pack(side="left", padx=3)
        ttk.Label(controls, text="Bekleme (ms):").pack(side="left", padx=(14, 4))
        ttk.Spinbox(controls, from_=100, to=3000, increment=100, textvariable=self.delay, width=6).pack(side="left")
        ttk.Button(controls, text="Tümünü karşılaştır", command=self.compare_all).pack(side="right", padx=3)

        body = ttk.Panedwindow(self.root, orient="horizontal")
        body.pack(fill="both", expand=True, padx=12, pady=4)
        graph_frame = ttk.LabelFrame(body, text="Ortam / maliyetli graf", padding=6)
        right = ttk.Frame(body)
        body.add(graph_frame, weight=3)
        body.add(right, weight=2)
        self.canvas = tk.Canvas(graph_frame, background="#f7f9fc", highlightthickness=0, height=440)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.fringe_box = ttk.LabelFrame(right, text="Fringe / yığın", padding=6)
        self.fringe_box.pack(fill="both", expand=True)
        self.fringe_text = tk.Text(self.fringe_box, height=12, wrap="word", font=("Consolas", 10), state="disabled")
        self.fringe_text.pack(fill="both", expand=True)
        self.log_box = ttk.LabelFrame(right, text="Adım açıklaması", padding=6)
        self.log_box.pack(fill="both", expand=True, pady=(8, 0))
        self.log_text = tk.Text(self.log_box, height=9, wrap="word", font=("Segoe UI", 10), state="disabled")
        self.log_text.pack(fill="both", expand=True)

        summary = ttk.LabelFrame(self.root, text="Sonuç", padding=8)
        summary.pack(fill="x", padx=12, pady=8)
        ttk.Label(summary, textvariable=self.status, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.table = ttk.Treeview(summary, columns=("path", "cost", "time"), show="headings", height=6)
        self.table.heading("path", text="Bulunan yol")
        self.table.heading("cost", text="Toplam yol maliyeti")
        self.table.heading("time", text="Çalışma süresi (s)")
        self.table.column("path", width=440)
        self.table.column("cost", width=170, anchor="center")
        self.table.column("time", width=190, anchor="center")
        self.table.pack(fill="x", pady=(6, 0))

    def _draw_graph(self, selected=None, expanded=(), path=()):
        self.canvas.delete("all")
        canvas_width = max(self.canvas.winfo_width(), 1)
        canvas_height = max(self.canvas.winfo_height(), 1)
        xs = [point[0] for point in POSITIONS.values()]
        ys = [point[1] for point in POSITIONS.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        margin_x, margin_y = 38, 46
        scale = min(
            max((canvas_width - 2 * margin_x) / (max_x - min_x), 0.1),
            max((canvas_height - 2 * margin_y) / (max_y - min_y), 0.1),
        )
        offset_x = (canvas_width - (max_x - min_x) * scale) / 2 - min_x * scale
        offset_y = (canvas_height - (max_y - min_y) * scale) / 2 - min_y * scale
        coords = {
            node: (x * scale + offset_x, y * scale + offset_y)
            for node, (x, y) in POSITIONS.items()
        }
        # Edges are drawn once; weight labels are placed near their midpoint.
        drawn = set()
        for a, neighbors in GRAPH.items():
            for b, cost in neighbors.items():
                key = tuple(sorted((a, b)))
                if key in drawn:
                    continue
                drawn.add(key)
                x1, y1 = coords[a]
                x2, y2 = coords[b]
                is_path = a in path and b in path and abs(path.index(a) - path.index(b)) == 1
                color = "#1f9d70" if is_path else "#aab4c3"
                width = 4 if is_path else 2
                self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width)
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                self.canvas.create_rectangle(mx - 13, my - 10, mx + 13, my + 10, fill="#ffffff", outline="")
                self.canvas.create_text(mx, my, text=str(cost), fill="#39465a", font=("Segoe UI", 9, "bold"))
        for node, (x, y) in coords.items():
            if node == selected:
                fill, outline = "#ffca66", "#d88900"
            elif node in path:
                fill, outline = "#a9e5ce", "#1f9d70"
            elif node in expanded:
                fill, outline = "#cde0ff", "#3974c6"
            elif node == self.source.get():
                fill, outline = "#bfe4ff", "#2582bb"
            elif node == self.target.get():
                fill, outline = "#ffd6d6", "#d24b4b"
            else:
                fill, outline = "#ffffff", "#75839a"
            self.canvas.create_oval(x - 24, y - 24, x + 24, y + 24, fill=fill, outline=outline, width=2)
            self.canvas.create_text(x, y, text=node, font=("Segoe UI", 12, "bold"), fill="#1f2937")
            self.canvas.create_text(x, y + 39, text=f"h={HEURISTIC[node]}", font=("Segoe UI", 8), fill="#64748b")
            if node == self.source.get():
                self.canvas.create_oval(x - 29, y - 29, x + 29, y + 29, outline="#2582bb", width=2)
            if node == self.target.get():
                self.canvas.create_oval(x - 33, y - 33, x + 33, y + 33, outline="#d24b4b", width=3)
        self.canvas.create_text(12, 10, anchor="nw",
                               text="Turuncu: seçilen  |  Mavi: genişletilen  |  Yeşil: bulunan yol  |  Kırmızı çerçeve: hedef",
                               fill="#526176", font=("Segoe UI", 8))
        self.canvas.create_text(12, 27, anchor="nw", text="Kenar sayıları = adım maliyeti   |   h = sezgisel tahmin",
                               fill="#526176", font=("Segoe UI", 9))

    def _on_canvas_resize(self, _event=None):
        if self.current and self.current.steps:
            step = self.current.steps[self.step_index]
            path = self.current.path if self.current.found and self.step_index == len(self.current.steps) - 1 else ()
            self._draw_graph(step.selected, step.expanded, path)
        else:
            self._draw_graph()

    def prepare(self):
        self.stop_play()
        source, target, name = self.source.get(), self.target.get(), self.algorithm.get()
        runner = RUNNERS[name]
        # Computation and timing finish before any visualization delay begins.
        result = runner(source, target)
        self.results[name] = result
        self.current = result
        self.step_index = 0
        self._update_table()
        self.status.set(f"{name}: {len(result.steps)} görselleştirme adımı hazır. Süre ölçümü animasyon beklemelerini içermez.")
        self._show_step()

    def _show_step(self):
        if not self.current:
            return
        steps = self.current.steps
        if not steps:
            return
        self.step_index = max(0, min(self.step_index, len(steps) - 1))
        step = steps[self.step_index]
        completed_path = self.current.path if self.current.found and self.step_index == len(steps) - 1 else ()
        self._draw_graph(step.selected, step.expanded, completed_path)
        left = "\n".join(step.fringe) if step.fringe else "(boş)"
        if step.fringe_other or self.current.name == "BDS":
            left += "\n\nDiğer yönün fringe:\n" + ("\n".join(step.fringe_other) or "(boş)")
        if step.stack:
            left += "\n\nArama yığını:\n" + " → ".join(step.stack)
        self._set_text(self.fringe_text, left)
        self._set_text(self.log_text,
                       f"Adım {self.step_index + 1}/{len(steps)}\nSeçilen düğüm: {step.selected or '—'}\n"
                       f"İncelenen ardıllar: {', '.join(step.expanded) or 'yok'}\n\n{step.note}")
        if self.step_index == len(steps) - 1:
            self._draw_graph(step.selected, step.expanded, completed_path)

    @staticmethod
    def _set_text(widget, value):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def next_step(self):
        if self.current and self.step_index < len(self.current.steps) - 1:
            self.step_index += 1
            self._show_step()
        else:
            self.stop_play()

    def previous(self):
        self.stop_play()
        if self.current and self.step_index > 0:
            self.step_index -= 1
            self._show_step()

    def toggle_play(self):
        if self.playing:
            self.stop_play()
            return
        if not self.current:
            self.prepare()
        self.playing = True
        self.play_button.configure(text="❚❚ Duraklat")
        self._play_tick()

    def _play_tick(self):
        if not self.playing:
            return
        if self.current and self.step_index < len(self.current.steps) - 1:
            self.step_index += 1
            self._show_step()
            self.after_id = self.root.after(max(100, self.delay.get()), self._play_tick)
        else:
            self.stop_play()

    def stop_play(self):
        self.playing = False
        if hasattr(self, "play_button"):
            self.play_button.configure(text="▶ Oynat")
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def compare_all(self):
        self.stop_play()
        source, target = self.source.get(), self.target.get()
        self.results = {name: RUNNERS[name](source, target) for name in ALGORITHMS}
        self._update_table()
        self.status.set("Bütün algoritmalar tamamlandı. BDS, kılavuzdaki düzene uygun olarak karşılaştırma tablosuna eklenmedi.")
        self.current = self.results[self.algorithm.get()]
        self.step_index = 0
        self._show_step()

    def _update_table(self):
        for row in self.table.get_children():
            self.table.delete(row)
        # The guide requests a combined comparison of the five non-BDS methods.
        for name in ("UCS", "IDS", "A*", "SMA*", "RBFS"):
            result = self.results.get(name)
            if result:
                route = " → ".join(result.path) if result.found else "Çözüm bulunamadı"
                cost = f"{result.cost:g}" if result.found else "—"
                self.table.insert("", "end", values=(name + "   |   " + route, cost, f"{result.elapsed:.8f}"))
        if self.current:
            if self.current.found:
                self.status.set(f"{self.current.name}: {' → '.join(self.current.path)}  |  Maliyet: {self.current.cost:g}  |  Süre: {self.current.elapsed:.8f} s")
            else:
                self.status.set(f"{self.current.name}: Bu başlangıç ve hedef arasında çözüm bulunamadı. Süre: {self.current.elapsed:.8f} s")


def main():
    root = tk.Tk()
    app = SearchApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.stop_play(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
