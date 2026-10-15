"""DividiPDF Cognomi - interfaccia desktop Windows, senza servizi cloud.

Avvio: python app.py
Dipendenze: PyMuPDF (pip install pymupdf). Tkinter e' incluso con Python su Windows.
"""
from __future__ import annotations

import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


try:
    from motore_pdf import Avviso, analizza_pdf, assegna_nomi_file, esporta_pdf
except ModuleNotFoundError as exc:
    # Nei test di compilazione non aprire finestre bloccanti.
    if "--self-test" in sys.argv:
        raise SystemExit(2)
    # Mostra una spiegazione leggibile anziche' la sola finestra traceback.
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "DividiPDF Cognomi - componente mancante",
        "Manca una libreria necessaria per leggere i PDF: "
        + str(exc.name or exc)
        + "\n\nPer sistemare il programma esegui "
        "CREA_EXE_WINDOWS.bat dalla cartella della nuova versione, "
        "e usa il pacchetto di compilazione GitHub incluso nel progetto.",
    )
    root.destroy()
    raise SystemExit(1)


# Palette: superfici chiare, navy profondo e blu vivace.
BG = "#F4F7FC"
WHITE = "#FFFFFF"
NAVY = "#10213A"
NAVY_LIGHT = "#1D3353"
BLUE = "#315FEA"
BLUE_HOVER = "#234ECB"
INK = "#152744"
MUTED = "#64748B"
BORDER = "#E3E9F2"
SOFT = "#F8FAFD"
GREEN = "#167B56"
GREEN_BG = "#EAF8F0"
RED = "#BF3646"
RED_BG = "#FFF0F2"

F_TITLE = ("Segoe UI", 23, "bold")
F_HEAD = ("Segoe UI", 12, "bold")
F_LABEL = ("Segoe UI", 10)
F_SMALL = ("Segoe UI", 9)
F_NUM = ("Segoe UI", 23, "bold")


def pretty_button(master, text: str, command, *, primary=False, width=None, font=F_LABEL):
    base, hover, fg = (BLUE, BLUE_HOVER, WHITE) if primary else ("#EDF2FB", "#DDE7F8", INK)
    btn = tk.Button(
        master, text=text, command=command, font=font, bd=0,
        bg=base, fg=fg, activebackground=hover, activeforeground=fg,
        cursor="hand2", padx=20, pady=11, relief="flat",
        highlightthickness=0, width=width,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=hover) if btn.cget("state") == "normal" else None)
    btn.bind("<Leave>", lambda e: btn.config(bg=base) if btn.cget("state") == "normal" else None)
    return btn


def label(parent, text, *, fg=INK, font=F_LABEL, bg=WHITE, **kwargs):
    return tk.Label(parent, text=text, font=font, fg=fg, bg=bg, **kwargs)


class Interfaccia(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DividiPDF Cognomi - test portatile")
        self.geometry("1220x810")
        self.minsize(1030, 695)
        self.configure(bg=BG)
        icon = Path(__file__).with_name("icona.ico")
        if icon.is_file():
            try:
                self.iconbitmap(str(icon))
            except tk.TclError:
                pass

        self.source: Path | None = None
        self.destination: Path | None = None
        self.signature: tuple[int, int] | None = None
        self.records: list[Avviso] = []
        self.busy = False
        self.tasks: queue.Queue = queue.Queue()
        self.zip_var = tk.BooleanVar(value=True)
        self.csv_var = tk.BooleanVar(value=True)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_table())

        self._configure_table_style()
        self._build()
        self.after(80, self._poll_events)

    def _configure_table_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Preview.Treeview", font=("Segoe UI", 10), rowheight=35,
                        background=WHITE, foreground=INK, fieldbackground=WHITE,
                        borderwidth=0, relief="flat")
        style.configure("Preview.Treeview.Heading", background=SOFT, foreground=MUTED,
                        font=("Segoe UI", 9, "bold"), padding=(11, 12),
                        relief="flat", borderwidth=0)
        style.map("Preview.Treeview", background=[("selected", "#E7EEFF")],
                  foreground=[("selected", INK)])
        style.map("Preview.Treeview.Heading", background=[("active", "#EEF3FA")])
        style.configure("Vertical.TScrollbar", troughcolor=WHITE, background="#D6DFEE",
                        bordercolor=WHITE, arrowcolor=MUTED)
        style.configure("Bar.Horizontal.TProgressbar", troughcolor="#E6ECF6",
                        background=BLUE, thickness=8, borderwidth=0)

    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        rail = tk.Frame(self, bg=NAVY, width=229)
        rail.grid(row=0, column=0, sticky="ns")
        rail.grid_propagate(False)

        brand = tk.Frame(rail, bg=NAVY)
        brand.pack(fill="x", padx=23, pady=(33, 37))
        square = tk.Label(brand, text="P", bg=BLUE, fg=WHITE,
                          font=("Segoe UI", 19, "bold"), width=2, height=1)
        square.pack(side="left", padx=(0, 11))
        names = tk.Frame(brand, bg=NAVY)
        names.pack(side="left")
        label(names, "DividiPDF", fg=WHITE, font=("Segoe UI", 15, "bold"), bg=NAVY).pack(anchor="w")
        label(names, "COGNOMI", fg="#99AFCB", font=("Segoe UI", 8, "bold"), bg=NAVY).pack(anchor="w")

        label(rail, "IL TUO FLUSSO", fg="#829AB8", bg=NAVY, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=25, pady=(7, 18))
        self.step_labels = []
        for number, title, detail in [
            ("01", "Carica", "Seleziona un PDF"),
            ("02", "Controlla", "Verifica i cognomi"),
            ("03", "Esporta", "Genera i file"),
        ]:
            item = tk.Frame(rail, bg=NAVY, padx=20, pady=13)
            item.pack(fill="x", padx=9, pady=3)
            badge = label(item, number, fg="#9CB7F9", bg=NAVY, font=("Segoe UI", 10, "bold"))
            badge.pack(side="left", anchor="n", padx=(2, 13))
            box = tk.Frame(item, bg=NAVY)
            box.pack(side="left", anchor="w")
            main = label(box, title, fg="#DAE4F4", bg=NAVY, font=("Segoe UI", 10, "bold"))
            main.pack(anchor="w")
            label(box, detail, fg="#829AB8", bg=NAVY, font=F_SMALL).pack(anchor="w", pady=(4, 0))
            self.step_labels.append((item, box, badge, main))
        self._highlight_step(0)

        bottom_rail = tk.Frame(rail, bg=NAVY_LIGHT, padx=13, pady=15)
        bottom_rail.pack(side="bottom", fill="x", padx=17, pady=22)
        label(bottom_rail, "DATI SEMPRE LOCALI", fg="#96E9C9", bg=NAVY_LIGHT,
              font=("Segoe UI", 9, "bold")).pack(anchor="w")
        label(bottom_rail, "I documenti non vengono\ninviati online.", fg="#C1D0E4",
              bg=NAVY_LIGHT, font=F_SMALL, justify="left").pack(anchor="w", pady=(5, 0))
        label(bottom_rail, "v1.3 test portatile · nessun auto-update", fg="#B3C5DF",
              bg=NAVY_LIGHT, font=("Segoe UI", 8)).pack(anchor="w", pady=(10, 0))

        main = tk.Frame(self, bg=BG)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(3, weight=1)

        title_row = tk.Frame(main, bg=BG)
        title_row.grid(row=0, column=0, sticky="ew", padx=30, pady=(23, 17))
        left_title = tk.Frame(title_row, bg=BG)
        left_title.pack(side="left", fill="x", expand=True)
        label(left_title, "I tuoi PDF, già ordinati.", fg=INK, font=F_TITLE, bg=BG).pack(anchor="w")
        label(left_title, "Da un documento a tanti avvisi, con il cognome giusto.",
              fg=MUTED, bg=BG, font=F_LABEL).pack(anchor="w", pady=(3, 0))
        tag = tk.Label(title_row, text="AVVISI PAGOPA  ·  MODELLO SALÒ", bg="#E8EFFF",
                       fg="#2C56AE", font=("Segoe UI", 8, "bold"), padx=12, pady=9)
        tag.pack(side="right", anchor="n", pady=7)

        cards = tk.Frame(main, bg=BG)
        cards.grid(row=1, column=0, sticky="ew", padx=30)
        cards.grid_columnconfigure(0, weight=1, uniform="source")
        cards.grid_columnconfigure(1, weight=1, uniform="source")
        file_card = self._card(cards)
        file_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        out_card = self._card(cards)
        out_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        label(file_card, "01  DOCUMENTO DA DIVIDERE", fg=MUTED,
              font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=19, pady=(17, 5))
        source_line = tk.Frame(file_card, bg=WHITE)
        source_line.pack(fill="x", padx=19, pady=(0, 8))
        self.source_title = label(source_line, "Nessun PDF selezionato", font=("Segoe UI", 11, "bold"),
                                  anchor="w")
        self.source_title.pack(side="left", fill="x", expand=True, pady=5)
        self.browse_source = pretty_button(source_line, "Sfoglia", self.choose_source)
        self.browse_source.pack(side="right", padx=(10, 0))
        self.source_info = label(file_card, "PDF con un avviso di pagamento per pagina", fg=MUTED, font=F_SMALL)
        self.source_info.pack(anchor="w", padx=19, pady=(0, 16))

        label(out_card, "02  DOVE SALVARE I FILE", fg=MUTED,
              font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=19, pady=(17, 5))
        output_line = tk.Frame(out_card, bg=WHITE)
        output_line.pack(fill="x", padx=19, pady=(0, 8))
        self.destination_title = label(output_line, "Stessa cartella del PDF", font=("Segoe UI", 11, "bold"), anchor="w")
        self.destination_title.pack(side="left", fill="x", expand=True, pady=5)
        self.browse_destination = pretty_button(output_line, "Cambia", self.choose_destination)
        self.browse_destination.pack(side="right", padx=(10, 0))
        self.destination_info = label(out_card, "Creero' una sottocartella senza sovrascrivere file esistenti",
                                      fg=MUTED, font=F_SMALL)
        self.destination_info.pack(anchor="w", padx=19, pady=(0, 16))

        mid = tk.Frame(main, bg=BG)
        mid.grid(row=2, column=0, sticky="ew", padx=30, pady=(14, 12))
        mid.grid_columnconfigure((0, 1, 2), weight=1, uniform="metrics")
        self.total_stat = self._stat_card(mid, 0, "PAGINE", "0", MUTED)
        self.ready_stat = self._stat_card(mid, 1, "PRONTI", "0", GREEN)
        self.issue_stat = self._stat_card(mid, 2, "DA VERIFICARE", "0", RED)

        table_card = self._card(main)
        table_card.grid(row=3, column=0, sticky="nsew", padx=30)
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(1, weight=1)

        preview_top = tk.Frame(table_card, bg=WHITE)
        preview_top.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 10))
        label(preview_top, "Anteprima dei destinatari", font=F_HEAD).pack(side="left", pady=7)
        self.edit_btn = pretty_button(preview_top, "Modifica selezionato", self.edit_selected,
                                      font=("Segoe UI", 9, "bold"))
        self.edit_btn.pack(side="right", padx=(9, 0))
        search_wrap = tk.Frame(preview_top, bg="#F2F5FA", highlightbackground=BORDER,
                               highlightthickness=1)
        search_wrap.pack(side="right")
        label(search_wrap, "Cerca", fg=MUTED, bg="#F2F5FA", font=F_SMALL).pack(side="left", padx=(10, 0))
        self.search = tk.Entry(search_wrap, textvariable=self.search_var, relief="flat", bd=0,
                               width=13, fg=INK, bg="#F2F5FA", font=F_LABEL)
        self.search.pack(side="left", padx=(7, 9), pady=9)
        self.search.insert(0, "")

        table_frame = tk.Frame(table_card, bg=WHITE)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=18)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        self.table = ttk.Treeview(table_frame, style="Preview.Treeview", show="headings", selectmode="browse",
                                  columns=("page", "full", "surname", "file", "state"))
        for key, title, width, anchor, stretch in [
            ("page", "PAG.", 60, "w", False),
            ("full", "DESTINATARIO", 180, "w", True),
            ("surname", "COGNOME", 165, "w", True),
            ("file", "NUOVO FILE", 220, "w", True),
            ("state", "STATO", 105, "center", False),
        ]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=55, anchor=anchor, stretch=stretch)
        self.table.tag_configure("odd", background=WHITE)
        self.table.tag_configure("even", background="#F8FAFE")
        self.table.tag_configure("issue", foreground=RED, background=RED_BG)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<Double-1>", lambda _e: self.edit_selected())
        self.table.bind("<Return>", lambda _e: self.edit_selected())

        guide = tk.Frame(table_card, bg=WHITE)
        guide.grid(row=2, column=0, sticky="ew", padx=18, pady=(7, 13))
        self.list_info = label(guide, "Seleziona un PDF e premi Analizza documento.", fg=MUTED, font=F_SMALL)
        self.list_info.pack(side="left")
        label(guide, "Doppio clic per correggere nome o cognome", fg=MUTED,
              font=F_SMALL).pack(side="right")

        bottom = tk.Frame(main, bg=BG)
        bottom.grid(row=4, column=0, sticky="ew", padx=30, pady=(13, 19))
        first = tk.Frame(bottom, bg=BG)
        first.pack(fill="x")
        left_opts = tk.Frame(first, bg=BG)
        left_opts.pack(side="left", pady=3)
        for v, txt in [(self.zip_var, "Crea archivio ZIP"), (self.csv_var, "Includi indice CSV")]:
            tk.Checkbutton(left_opts, text=txt, variable=v, bg=BG, fg=INK,
                           activebackground=BG, activeforeground=INK, selectcolor=WHITE,
                           font=("Segoe UI", 9), cursor="hand2", bd=0,
                           highlightthickness=0).pack(side="left", padx=(0, 17))

        self.export_btn = pretty_button(first, "02   Genera i PDF", self.export, primary=True,
                                         font=("Segoe UI", 10, "bold"))
        self.export_btn.pack(side="right", padx=(10, 0))
        self.scan_btn = pretty_button(first, "01   Analizza documento", self.scan,
                                       font=("Segoe UI", 10, "bold"))
        self.scan_btn.pack(side="right")

        status_line = tk.Frame(bottom, bg=BG)
        status_line.pack(fill="x", pady=(14, 0))
        self.progress = ttk.Progressbar(status_line, orient="horizontal", mode="determinate",
                                         maximum=100, style="Bar.Horizontal.TProgressbar")
        self.progress.pack(fill="x")
        self.status_text = label(status_line, "Pronto. Nessun file viene modificato senza la tua conferma.",
                                 fg=MUTED, bg=BG, font=F_SMALL)
        self.status_text.pack(anchor="w", pady=(5, 0))
        self._refresh_enabled()

    def _highlight_step(self, number: int):
        for i, (row, col, badge, main) in enumerate(self.step_labels):
            bg = NAVY_LIGHT if i == number else NAVY
            row.config(bg=bg)
            col.config(bg=bg)
            badge.config(bg=bg, fg="#8EB3FF" if i == number else "#829AB8")
            main.config(bg=bg, fg=WHITE if i == number else "#DAE4F4")
            for widget in col.winfo_children():
                widget.config(bg=bg)

    def _card(self, master):
        return tk.Frame(master, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)

    def _stat_card(self, master, grid_col, title, value, tone):
        box = self._card(master)
        box.grid(row=0, column=grid_col, sticky="ew", padx=(0 if grid_col == 0 else 7, 0 if grid_col == 2 else 7))
        label(box, title, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=17, pady=(11, 0))
        number = label(box, value, fg=tone, font=F_NUM)
        number.pack(anchor="w", padx=17, pady=(0, 10))
        return number

    @staticmethod
    def _short_path(path: Path | None, limit=40):
        if not path:
            return ""
        string = str(path)
        return ("..." + string[-(limit - 3):]) if len(string) > limit else string

    @staticmethod
    def _stat_signature(path: Path):
        stat = path.stat()
        return stat.st_size, stat.st_mtime_ns

    def choose_source(self):
        path = filedialog.askopenfilename(parent=self, title="Seleziona il PDF da dividere",
                                          filetypes=[("File PDF", "*.pdf"), ("Tutti i file", "*.*")])
        if not path:
            return
        self.source = Path(path)
        self.source_title.config(text=self.source.name[:36] + ("…" if len(self.source.name) > 36 else ""))
        self.source_info.config(text=self._short_path(self.source, 58))
        self.destination = self.source.parent
        self._update_destination()
        self.records = []
        self.signature = None
        self.search_var.set("")
        self.progress["value"] = 0
        self.status_text.config(text="Documento caricato. Premi 'Analizza documento'.")
        self._highlight_step(0)
        self.refresh_table()
        self._refresh_enabled()

    def choose_destination(self):
        init = str(self.destination or Path.home())
        path = filedialog.askdirectory(parent=self, title="Dove vuoi salvare i PDF?", initialdir=init)
        if path:
            self.destination = Path(path)
            self._update_destination()

    def _update_destination(self):
        if self.destination:
            self.destination_title.config(text=self.destination.name or str(self.destination))
            self.destination_info.config(text=self._short_path(self.destination, 58))

    def _refresh_enabled(self):
        self.scan_btn.config(state="normal" if self.source and not self.busy else "disabled")
        ok = bool(self.records) and all(r.cognome.strip() for r in self.records)
        self.export_btn.config(state="normal" if ok and not self.busy else "disabled")
        self.edit_btn.config(state="normal" if self.records and not self.busy else "disabled")
        self.browse_source.config(state="normal" if not self.busy else "disabled")
        self.browse_destination.config(state="normal" if not self.busy else "disabled")

    def refresh_table(self):
        prev = self.table.selection()
        keep = prev[0] if prev else ""
        for item in self.table.get_children():
            self.table.delete(item)
        key = self.search_var.get().strip().casefold()
        shown = 0
        for rec in self.records:
            if key and key not in (rec.destinatario + " " + rec.cognome + " " + rec.file + " " + str(rec.pagina)).casefold():
                continue
            tag = "issue" if not rec.cognome.strip() else ("even" if shown % 2 else "odd")
            state = "Da verificare" if not rec.cognome.strip() else "Pronto"
            self.table.insert("", "end", iid=str(rec.pagina), tags=(tag,),
                              values=(f"{rec.pagina:02}", rec.destinatario or "-",
                                      rec.cognome or "Da inserire", rec.file or "-", state))
            shown += 1
        if keep and self.table.exists(keep):
            self.table.selection_set(keep)
        total, issues = len(self.records), sum(not r.cognome.strip() for r in self.records)
        self.total_stat.config(text=str(total))
        self.ready_stat.config(text=str(total - issues))
        self.issue_stat.config(text=str(issues))
        if total:
            self.list_info.config(text=f"{shown} di {total} pagine visualizzate" +
                                  (f"  ·  {issues} da correggere prima di esportare" if issues else "  ·  tutti i cognomi riconosciuti"))
        else:
            self.list_info.config(text="Seleziona un PDF e premi Analizza documento.")
        self._refresh_enabled()

    def scan(self):
        if not self.source or self.busy:
            return
        self._set_busy(True, "Lettura del documento...")
        self._highlight_step(1)
        path = self.source

        def worker():
            try:
                found = analizza_pdf(path, progress=lambda done, total: self.tasks.put(("progress", done, total)))
                signature = self._stat_signature(path)
                self.tasks.put(("scan_ok", found, signature))
            except Exception as exc:
                self.tasks.put(("fail", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def export(self):
        if not self.source or not self.destination or self.busy:
            return
        if not self.records or any(not rec.cognome.strip() for rec in self.records):
            messagebox.showwarning("Verifica necessaria", "Correggi i cognomi mancanti prima di esportare.", parent=self)
            return
        try:
            if self.signature != self._stat_signature(self.source):
                messagebox.showwarning("PDF modificato", "Il documento e' cambiato dall'ultima analisi. Analizzalo di nuovo.", parent=self)
                return
        except OSError as exc:
            messagebox.showerror("Documento non trovato", str(exc), parent=self)
            return
        self._set_busy(True, "Generazione dei PDF in corso...")
        self._highlight_step(2)
        path, dest = self.source, self.destination
        records = [Avviso(**vars(r)) for r in self.records]
        zip_enabled, csv_enabled = self.zip_var.get(), self.csv_var.get()

        def worker():
            try:
                folder, zip_path = esporta_pdf(path, records, dest, zip_enabled=zip_enabled,
                                               csv_enabled=csv_enabled,
                                               progress=lambda done, total: self.tasks.put(("progress", done, total)))
                self.tasks.put(("export_ok", folder, zip_path, len(records)))
            except Exception as exc:
                self.tasks.put(("fail", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self):
        try:
            while True:
                payload = self.tasks.get_nowait()
                event = payload[0]
                if event == "progress":
                    _, done, total = payload
                    self.progress["value"] = round(done * 100 / total) if total else 0
                    self.status_text.config(text=f"Elaborazione: {done} di {total} pagine")
                elif event == "scan_ok":
                    _, found, signature = payload
                    self.records, self.signature = found, signature
                    self._set_busy(False)
                    self.refresh_table()
                    issues = sum(not r.cognome.strip() for r in found)
                    msg = f"Analisi completata: {len(found)} pagine, {issues} da verificare."
                    self.status_text.config(text=msg)
                    if issues:
                        messagebox.showwarning("Controllo richiesto", msg + "\nDoppio clic sulle righe rosse per correggerle.", parent=self)
                elif event == "export_ok":
                    _, folder, zip_path, count = payload
                    self._set_busy(False)
                    self.progress["value"] = 100
                    self.status_text.config(text=f"Completato: {count} file salvati in {folder}")
                    self._show_success(folder, zip_path, count)
                elif event == "fail":
                    self._set_busy(False)
                    self.status_text.config(text="Operazione interrotta. Nessun file originale e' stato modificato.")
                    messagebox.showerror("Impossibile completare", payload[1], parent=self)
        except queue.Empty:
            pass
        self.after(80, self._poll_events)

    def _set_busy(self, flag, status=None):
        self.busy = flag
        if flag:
            self.progress["value"] = 0
        if status:
            self.status_text.config(text=status)
        self._refresh_enabled()

    def edit_selected(self):
        if self.busy:
            return
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Seleziona una riga", "Seleziona un destinatario dalla tabella.", parent=self)
            return
        rec = next((r for r in self.records if str(r.pagina) == selected[0]), None)
        if rec is None:
            return
        win = tk.Toplevel(self)
        win.title(f"Modifica pagina {rec.pagina}")
        win.configure(bg=WHITE)
        win.transient(self)
        win.grab_set()
        win.resizable(False, False)
        win.geometry("505x395")
        win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - 505) // 2
        y = self.winfo_rooty() + (self.winfo_height() - 395) // 2
        win.geometry(f"+{x}+{y}")

        label(win, f"Pagina {rec.pagina}  ·  Modifica nominativo", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=27, pady=(25, 5))
        label(win, "Controlla il cognome sul PDF originale prima di salvare.", fg=MUTED).pack(anchor="w", padx=27)
        if rec.errore:
            label(win, "Verifica: " + rec.errore[:75], fg=RED,
                  font=F_SMALL, wraplength=455, justify="left").pack(anchor="w", padx=27, pady=(6, 0))
        label(win, "Nome", fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=27, pady=(19, 5))
        first = tk.Entry(win, font=("Segoe UI", 11), relief="solid", bd=1, highlightthickness=0)
        first.pack(fill="x", padx=27, ipady=8)
        first.insert(0, rec.nome or (rec.destinatario.split()[0] if rec.destinatario else ""))
        label(win, "Cognome (anche composto)", fg=MUTED,
              font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=27, pady=(14, 5))
        surname = tk.Entry(win, font=("Segoe UI", 11), relief="solid", bd=1, highlightthickness=0)
        surname.pack(fill="x", padx=27, ipady=8)
        surname.insert(0, rec.cognome)
        surname.focus_set()
        buttons = tk.Frame(win, bg=WHITE)
        buttons.pack(fill="x", padx=27, pady=(22, 0))
        pretty_button(buttons, "Annulla", win.destroy).pack(side="right", padx=(9, 0))

        def save():
            name, cognome = first.get().strip(), surname.get().strip()
            if not name or not cognome:
                messagebox.showwarning("Campi obbligatori", "Inserisci nome e cognome.", parent=win)
                return
            if any(char in cognome for char in "/\\:*?\"<>|"):
                messagebox.showwarning("Cognome non valido", "Rimuovi i caratteri speciali dal cognome.", parent=win)
                return
            rec.nome, rec.cognome = name, cognome
            rec.destinatario = f"{name} {cognome}"
            rec.errore = ""
            assegna_nomi_file(self.records)
            win.destroy()
            self.refresh_table()
            if self.table.exists(str(rec.pagina)):
                self.table.selection_set(str(rec.pagina))
            self.status_text.config(text=f"Pagina {rec.pagina} aggiornata. I nomi file sono stati ricalcolati.")

        pretty_button(buttons, "Salva modifiche", save, primary=True).pack(side="right")
        win.bind("<Return>", lambda _event: save())
        win.bind("<Escape>", lambda _event: win.destroy())
        self.wait_window(win)

    def _show_success(self, folder: Path, zip_path: Path | None, count: int):
        win = tk.Toplevel(self)
        win.title("Esportazione completata")
        win.configure(bg=WHITE)
        win.geometry("510x285")
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()
        win.update_idletasks()
        win.geometry(f"+{self.winfo_rootx() + (self.winfo_width() - 510)//2}+{self.winfo_rooty() + (self.winfo_height() - 285)//2}")
        label(win, "Operazione completata!", fg=GREEN, font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=29, pady=(26, 8))
        label(win, f"Ho creato {count} PDF individuali, ciascuno rinominato\ncon il cognome del destinatario.",
              font=F_LABEL, justify="left").pack(anchor="w", padx=29)
        label(win, "Salvati in: " + self._short_path(folder, 60), fg=MUTED,
              font=F_SMALL, justify="left").pack(anchor="w", padx=29, pady=(14, 0))
        if zip_path:
            label(win, "Archivio ZIP: " + zip_path.name, fg=MUTED,
                  font=F_SMALL).pack(anchor="w", padx=29, pady=(5, 0))
        actions = tk.Frame(win, bg=WHITE)
        actions.pack(side="bottom", fill="x", padx=29, pady=25)
        pretty_button(actions, "Chiudi", win.destroy).pack(side="right", padx=(10, 0))
        pretty_button(actions, "Apri la cartella", lambda: self._open_folder(folder),
                      primary=True).pack(side="right")

    def _open_folder(self, path: Path):
        try:
            if sys.platform == "win32":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError as exc:
            messagebox.showwarning("Apri manualmente", f"Percorso: {path}\n{exc}", parent=self)


def verifica_pacchetto() -> int:
    """Test non grafico per verificare moduli inclusi anche nell'EXE PyInstaller."""
    import tempfile
    import pymupdf
    try:
        with tempfile.TemporaryDirectory(prefix="DividiPDF_check_") as tmp:
            folder = Path(tmp)
            sample = folder / "test.pdf"
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((312, 170), "Mario Rossi")
                page.insert_text((250, 475), "Destinatario Mario Rossi")
                page.insert_text((300, 140), "Cod. Fiscale RSSMRA70A01H501T")
                doc.save(sample)
            records = analizza_pdf(sample)
            if len(records) != 1 or records[0].cognome != "Rossi":
                return 3
            target, _ = esporta_pdf(sample, records, folder, zip_enabled=False, csv_enabled=False)
            if not (target / "Rossi.pdf").is_file():
                return 4
            with pymupdf.open(target / "Rossi.pdf") as generated:
                if generated.page_count != 1:
                    return 5
        return 0
    except Exception:
        return 9


if __name__ == "__main__":
    # Versione portatile di test: nessun installer e nessun updater in background.
    if "--self-test" in sys.argv:
        raise SystemExit(verifica_pacchetto())
    Interfaccia().mainloop()
