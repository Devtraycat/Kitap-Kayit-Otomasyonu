# Başlangıç Tarihi: 20.05.2021
# Orijinal Geliştirici: yazilimfuryasi.com (@yazilimfuryasi)
# Güncelleme & Katkılar: Devtraycat (2026)

from __future__ import annotations

import csv
import sqlite3
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import (
    BOTH,
    BOTTOM,
    E,
    END,
    EW,
    HORIZONTAL,
    LEFT,
    N,
    NS,
    RIGHT,
    S,
    VERTICAL,
    W,
    X,
    Menu,
    Tk,
    Toplevel,
    filedialog,
    messagebox,
    ttk,
)

DB_PATH = Path(__file__).resolve().parent / "baglan.sql"
CURRENT_YEAR = datetime.now().year
CSV_HEADERS = [
    "ID",
    "Kitap Adı",
    "Yazar",
    "Yayın Evi",
    "Sayfa Sayısı",
    "Baskı",
    "Yayın Yılı",
]


class KitapDB:
    """SQLite veritabanı katmanı — mevcut baglan.sql şemasıyla tam uyumlu."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        self.conn = sqlite3.connect(str(db_path))
        self.cursor = self.conn.cursor()
        self.init_schema()

    def init_schema(self) -> None:
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS kitaplar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                Kitap_Adi VARCHAR(120) NOT NULL,
                Yazar VARCHAR(120) DEFAULT '',
                Yayin_Evi VARCHAR(120) DEFAULT '',
                Sayfa_Sayisi INT DEFAULT 0,
                Baski INT DEFAULT 1,
                Yayin_Yili INT
            )
            """
        )
        self.conn.commit()

    def add(
        self,
        kitap_adi: str,
        yazar: str,
        yayin_evi: str,
        sayfa_sayisi: int,
        baski: int,
        yayin_yili: int,
    ) -> int:
        self.cursor.execute(
            """
            INSERT INTO kitaplar
                (Kitap_Adi, Yazar, Yayin_Evi, Sayfa_Sayisi, Baski, Yayin_Yili)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (kitap_adi, yazar, yayin_evi, sayfa_sayisi, baski, yayin_yili),
        )
        self.conn.commit()
        return int(self.cursor.lastrowid)

    def fetch_all(self, query: str = "") -> list[tuple]:
        q = query.strip()
        if not q:
            self.cursor.execute(
                """
                SELECT id, Kitap_Adi, Yazar, Yayin_Evi, Sayfa_Sayisi, Baski, Yayin_Yili
                FROM kitaplar
                ORDER BY id DESC
                """
            )
        else:
            like = f"%{q}%"
            self.cursor.execute(
                """
                SELECT id, Kitap_Adi, Yazar, Yayin_Evi, Sayfa_Sayisi, Baski, Yayin_Yili
                FROM kitaplar
                WHERE Kitap_Adi LIKE ? OR Yazar LIKE ? OR Yayin_Evi LIKE ?
                ORDER BY id DESC
                """,
                (like, like, like),
            )
        return self.cursor.fetchall()

    def update(
        self,
        book_id: int,
        kitap_adi: str,
        yazar: str,
        yayin_evi: str,
        sayfa_sayisi: int,
        baski: int,
        yayin_yili: int,
    ) -> None:
        self.cursor.execute(
            """
            UPDATE kitaplar
            SET Kitap_Adi = ?, Yazar = ?, Yayin_Evi = ?,
                Sayfa_Sayisi = ?, Baski = ?, Yayin_Yili = ?
            WHERE id = ?
            """,
            (kitap_adi, yazar, yayin_evi, sayfa_sayisi, baski, yayin_yili, book_id),
        )
        self.conn.commit()

    def delete(self, book_id: int) -> None:
        self.cursor.execute("DELETE FROM kitaplar WHERE id = ?", (book_id,))
        self.conn.commit()

    def export_csv(self, path: Path | str, query: str = "") -> int:
        rows = self.fetch_all(query)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(CSV_HEADERS)
            writer.writerows(rows)
        return len(rows)

    def close(self) -> None:
        self.conn.close()


def validate_book_fields(
    kitap_adi: str,
    yazar: str,
    yayin_evi: str,
    sayfa_str: str,
    baski_str: str,
    yil_str: str,
) -> tuple[str, str, str, int, int, int]:
    """Form alanlarını doğrular; hata durumunda ValueError fırlatır."""
    adi = kitap_adi.strip()
    if not adi:
        raise ValueError("Kitap adı boş bırakılamaz.")

    def parse_int(raw: str, label: str, low: int, high: int) -> int:
        try:
            val = int(raw.strip())
        except ValueError as exc:
            raise ValueError(f"{label} geçerli bir sayı olmalıdır.") from exc
        if not (low <= val <= high):
            raise ValueError(f"{label} {low} ile {high} arasında olmalıdır.")
        return val

    sayfa = parse_int(sayfa_str, "Sayfa sayısı", 1, 20000)
    baski = parse_int(baski_str, "Kaçıncı baskı", 1, 999)
    yil = parse_int(yil_str, "Yayın yılı", 1000, CURRENT_YEAR)
    return adi, yazar.strip(), yayin_evi.strip(), sayfa, baski, yil


def format_book_row(values: tuple | list) -> str:
    _, adi, yazar, yayin_evi, sayfa, baski, yil = values
    meta = ", ".join(p for p in [str(yayin_evi).strip(), str(yil).strip()] if p)
    head = f"{adi} — {yazar}" if str(yazar).strip() else str(adi)
    if meta:
        head = f"{head} ({meta})"
    return f"{head} | {sayfa} sayfa, {baski}. baskı"


class KitapApp:
    def __init__(self, master: Tk) -> None:
        self.master = master
        self.db = KitapDB()
        self.sort_state: dict[str, bool] = {}

        self.master.title("Kitap Kayıt Otomasyonu")
        self.master.geometry("860x560")
        self.master.minsize(720, 460)
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)

        style = ttk.Style(self.master)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        self.container = ttk.Frame(self.master, padding=14)
        self.container.pack(fill=BOTH, expand=True)

        nav = ttk.Frame(self.container)
        nav.pack(fill=X, pady=(0, 12))

        ttk.Button(nav, text="Kitap Ekle", command=self.show_add_view, width=16).pack(
            side=LEFT, padx=(0, 8)
        )
        ttk.Button(
            nav, text="Kitap Listele", command=self.show_list_view, width=16
        ).pack(side=LEFT, padx=(0, 8))
        ttk.Button(nav, text="CSV Dışa Aktar", command=self.export_csv, width=16).pack(
            side=RIGHT
        )

        self.content = ttk.Frame(self.container)
        self.content.pack(fill=BOTH, expand=True)

        self.status_lbl = ttk.Label(self.container, text="", foreground="#2563EB")
        self.status_lbl.pack(fill=X, pady=(8, 0))

        credit = ttk.Label(
            self.master,
            text="Orijinal geliştirici: yazilimfuryasi.com (@yazilimfuryasi)  ·  Katkı: Devtraycat",
            foreground="#6B7280",
            cursor="hand2",
            font=("TkDefaultFont", 8),
        )
        credit.pack(side=BOTTOM, pady=(0, 6))
        credit.bind(
            "<Button-1>",
            lambda _e: webbrowser.open_new("https://www.instagram.com/yazilimfuryasi/"),
        )

        self.tv: ttk.Treeview | None = None
        self.search_entry: ttk.Entry | None = None
        self.summary_lbl: ttk.Label | None = None
        self.current_query = ""

        self.show_list_view()

    def set_status(self, text: str, error: bool = False) -> None:
        self.status_lbl.config(
            text=text, foreground="#DC2626" if error else "#16A34A"
        )
        self.master.after(3000, lambda: self.status_lbl.config(text=""))

    def clear_content(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()
        self.tv = None
        self.search_entry = None
        self.summary_lbl = None

    def show_add_view(self) -> None:
        self.clear_content()
        form = ttk.LabelFrame(self.content, text="Yeni Kitap Kaydı", padding=18)
        form.pack(pady=16)

        fields: dict[str, ttk.Widget] = {}

        def add_entry(row: int, label: str) -> ttk.Entry:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky=W, pady=6, padx=(0, 12))
            entry = ttk.Entry(form, width=40)
            entry.grid(row=row, column=1, sticky=EW, pady=6)
            return entry

        def add_spin(row: int, label: str, low: int, high: int, default: int) -> ttk.Spinbox:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky=W, pady=6, padx=(0, 12))
            spin = ttk.Spinbox(form, from_=low, to=high, width=10)
            spin.set(str(default))
            spin.grid(row=row, column=1, sticky=W, pady=6)
            return spin

        e_adi = add_entry(0, "Kitap Adı:")
        e_yazar = add_entry(1, "Yazar:")
        e_yayin = add_entry(2, "Yayın Evi:")
        s_sayfa = add_spin(3, "Sayfa Sayısı:", 1, 20000, 100)
        s_baski = add_spin(4, "Kaçıncı Baskı:", 1, 999, 1)
        s_yil = add_spin(5, "Yayın Yılı:", 1000, CURRENT_YEAR, CURRENT_YEAR)
        fields["adi"] = e_adi

        def save() -> None:
            try:
                data = validate_book_fields(
                    e_adi.get(),
                    e_yazar.get(),
                    e_yayin.get(),
                    s_sayfa.get(),
                    s_baski.get(),
                    s_yil.get(),
                )
                self.db.add(*data)
            except ValueError as err:
                messagebox.showwarning("Eksik veya Hatalı Bilgi", str(err), parent=self.master)
                return
            except sqlite3.Error as err:
                messagebox.showerror("Veritabanı Hatası", str(err), parent=self.master)
                return

            e_adi.delete(0, END)
            e_yazar.delete(0, END)
            e_yayin.delete(0, END)
            s_sayfa.set("100")
            s_baski.set("1")
            s_yil.set(str(CURRENT_YEAR))
            e_adi.focus_set()
            self.set_status("Kitap kaydedildi.")

        btn_row = ttk.Frame(form)
        btn_row.grid(row=6, column=1, sticky=E, pady=(14, 0))
        ttk.Button(btn_row, text="Kaydet", command=save, width=16).pack(side=RIGHT)
        e_adi.focus_set()

    def show_list_view(self) -> None:
        self.clear_content()

        top = ttk.Frame(self.content)
        top.pack(fill=X, pady=(0, 8))

        ttk.Label(top, text="Ara:").pack(side=LEFT, padx=(0, 6))
        self.search_entry = ttk.Entry(top, width=36)
        self.search_entry.pack(side=LEFT, padx=(0, 6))
        if self.current_query:
            self.search_entry.insert(0, self.current_query)
        self.search_entry.bind("<Return>", lambda _e: self.refresh_table())
        self.search_entry.bind("<KeyRelease>", lambda _e: self.refresh_table())

        ttk.Button(top, text="Ara", command=self.refresh_table, width=8).pack(
            side=LEFT, padx=(0, 4)
        )
        ttk.Button(top, text="Temizle", command=self.clear_search, width=8).pack(
            side=LEFT, padx=(0, 8)
        )
        ttk.Button(top, text="Yenile", command=self.refresh_table, width=9).pack(
            side=RIGHT
        )

        table_frame = ttk.Frame(self.content)
        table_frame.pack(fill=BOTH, expand=True)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        cols = ("id", "adi", "yazar", "yayin", "sayfa", "baski", "yil")
        widths = (44, 240, 175, 130, 82, 58, 76)
        self.tv = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")

        for col, header, w in zip(cols, CSV_HEADERS, widths):
            self.tv.heading(
                col,
                text=header,
                command=lambda c=col: self.sort_by_column(c),
            )
            self.tv.column(
                col,
                width=w,
                minwidth=40,
                anchor=E if col in ("id", "sayfa", "baski", "yil") else W,
            )

        yscroll = ttk.Scrollbar(table_frame, orient=VERTICAL, command=self.tv.yview)
        xscroll = ttk.Scrollbar(table_frame, orient=HORIZONTAL, command=self.tv.xview)
        self.tv.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tv.grid(row=0, column=0, sticky=N + S + E + W)
        yscroll.grid(row=0, column=1, sticky=NS)
        xscroll.grid(row=1, column=0, sticky=EW)

        self.tv.bind("<Double-1>", lambda _e: self.open_edit_dialog())
        self.tv.bind("<Button-3>", self.show_context_menu)
        self.tv.bind("<Button-2>", self.show_context_menu)  # macOS sağ tık

        bottom = ttk.Frame(self.content)
        bottom.pack(fill=X, pady=(8, 0))
        self.summary_lbl = ttk.Label(bottom, text="")
        self.summary_lbl.pack(side=LEFT)

        ttk.Button(bottom, text="Seçileni Düzenle", command=self.open_edit_dialog).pack(
            side=RIGHT, padx=(6, 0)
        )
        ttk.Button(bottom, text="Kopyala", command=self.copy_selected).pack(side=RIGHT)

        self.refresh_table()

    def clear_search(self) -> None:
        if self.search_entry is not None:
            self.search_entry.delete(0, END)
        self.current_query = ""
        self.refresh_table()

    def refresh_table(self) -> None:
        if self.tv is None:
            return
        query = self.search_entry.get().strip() if self.search_entry is not None else ""
        self.current_query = query
        try:
            rows = self.db.fetch_all(query)
        except sqlite3.Error as err:
            messagebox.showerror("Veritabanı Hatası", str(err), parent=self.master)
            return

        self.tv.delete(*self.tv.get_children())
        total_pages = 0
        for row in rows:
            self.tv.insert("", END, values=row)
            try:
                total_pages += int(row[4] or 0)
            except (TypeError, ValueError):
                pass

        if self.summary_lbl is not None:
            prefix = "Bulunan" if query else "Toplam"
            self.summary_lbl.config(
                text=f"{prefix}: {len(rows)} kitap · {total_pages:,} sayfa".replace(",", ".")
            )

    def sort_by_column(self, col: str) -> None:
        if self.tv is None:
            return
        reverse = self.sort_state.get(col, False)
        numeric_cols = {"id", "sayfa", "baski", "yil"}

        items = [(self.tv.set(k, col), k) for k in self.tv.get_children("")]
        if col in numeric_cols:
            def key_fn(item: tuple[str, str]):
                try:
                    return int(item[0])
                except ValueError:
                    return -1
        else:
            def key_fn(item: tuple[str, str]):
                return item[0].casefold()

        items.sort(key=key_fn, reverse=reverse)
        for index, (_, iid) in enumerate(items):
            self.tv.move(iid, "", index)
        self.sort_state[col] = not reverse

    def _get_selected_values(self) -> tuple | None:
        if self.tv is None:
            return None
        selected = self.tv.focus()
        if not selected:
            messagebox.showinfo("Seçim Yok", "Lütfen önce bir kitap seçin.", parent=self.master)
            return None
        values = self.tv.item(selected).get("values")
        if not values:
            return None
        return tuple(values)

    def show_context_menu(self, event) -> None:
        if self.tv is None:
            return
        iid = self.tv.identify_row(event.y)
        if not iid:
            return
        self.tv.selection_set(iid)
        self.tv.focus(iid)

        menu = Menu(self.master, tearoff=0)
        menu.add_command(label="Düzenle / Sil", command=self.open_edit_dialog)
        menu.add_command(label="Bilgiyi Kopyala", command=self.copy_selected)
        menu.tk_popup(event.x_root, event.y_root)

    def open_edit_dialog(self) -> None:
        values = self._get_selected_values()
        if values is None:
            return
        book_id = int(values[0])

        win = Toplevel(self.master)
        win.title(f"Kitap Düzenle — ID: {book_id}")
        win.resizable(False, False)
        win.transient(self.master)
        win.grab_set()

        frame = ttk.Frame(win, padding=16)
        frame.pack(fill=BOTH, expand=True)

        def row_entry(r: int, label: str, val: object) -> ttk.Entry:
            ttk.Label(frame, text=label).grid(row=r, column=0, sticky=W, pady=5, padx=(0, 10))
            entry = ttk.Entry(frame, width=36)
            entry.insert(0, str(val))
            entry.grid(row=r, column=1, sticky=EW, pady=5)
            return entry

        def row_spin(r: int, label: str, low: int, high: int, val: object) -> ttk.Spinbox:
            ttk.Label(frame, text=label).grid(row=r, column=0, sticky=W, pady=5, padx=(0, 10))
            spin = ttk.Spinbox(frame, from_=low, to=high, width=10)
            spin.set(str(val))
            spin.grid(row=r, column=1, sticky=W, pady=5)
            return spin

        e_adi = row_entry(0, "Kitap Adı:", values[1])
        e_yazar = row_entry(1, "Yazar:", values[2])
        e_yayin = row_entry(2, "Yayın Evi:", values[3])
        s_sayfa = row_spin(3, "Sayfa Sayısı:", 1, 20000, values[4])
        s_baski = row_spin(4, "Kaçıncı Baskı:", 1, 999, values[5])
        s_yil = row_spin(5, "Yayın Yılı:", 1000, CURRENT_YEAR, values[6])

        def save_changes() -> None:
            try:
                data = validate_book_fields(
                    e_adi.get(),
                    e_yazar.get(),
                    e_yayin.get(),
                    s_sayfa.get(),
                    s_baski.get(),
                    s_yil.get(),
                )
                self.db.update(book_id, *data)
            except ValueError as err:
                messagebox.showwarning("Eksik veya Hatalı Bilgi", str(err), parent=win)
                return
            except sqlite3.Error as err:
                messagebox.showerror("Veritabanı Hatası", str(err), parent=win)
                return

            win.destroy()
            self.refresh_table()
            self.set_status("Kayıt güncellendi.")

        def delete_book() -> None:
            if not messagebox.askyesno(
                "Silme Onayı",
                f"'{values[1]}' kaydını silmek istediğinize emin misiniz?",
                parent=win,
            ):
                return
            try:
                self.db.delete(book_id)
            except sqlite3.Error as err:
                messagebox.showerror("Veritabanı Hatası", str(err), parent=win)
                return

            win.destroy()
            self.refresh_table()
            self.set_status("Kayıt silindi.")

        btns = ttk.Frame(frame)
        btns.grid(row=6, column=0, columnspan=2, sticky=EW, pady=(14, 0))
        ttk.Button(btns, text="Sil", command=delete_book).pack(side=LEFT)
        ttk.Button(btns, text="İptal", command=win.destroy).pack(side=RIGHT, padx=(6, 0))
        ttk.Button(btns, text="Kaydet", command=save_changes).pack(side=RIGHT)

    def copy_selected(self) -> None:
        values = self._get_selected_values()
        if values is None:
            return
        formatted = format_book_row(values)
        self.master.clipboard_clear()
        self.master.clipboard_append(formatted)
        self.set_status("Panoya kopyalandı.")

    def export_csv(self) -> None:
        default_name = f"kitaplar_{datetime.now().strftime('%Y%m%d')}.csv"
        path = filedialog.asksaveasfilename(
            parent=self.master,
            title="CSV Olarak Dışa Aktar",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV Dosyası", "*.csv"), ("Tüm Dosyalar", "*.*")],
        )
        if not path:
            return
        try:
            count = self.db.export_csv(path, self.current_query)
        except OSError as err:
            messagebox.showerror("Dışa Aktarma Hatası", str(err), parent=self.master)
            return
        self.set_status(f"{count} kayıt CSV olarak dışa aktarıldı.")

    def on_close(self) -> None:
        self.db.close()
        self.master.destroy()


def main() -> None:
    root = Tk()
    KitapApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
