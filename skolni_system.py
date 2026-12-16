"""Školní systém – ukázková CRUD aplikace Tkinter + MySQL.

Pro připojení k databázi MySQL je potřeba otevřít příkazový řádek (CMD) a spustit následující příkaz:
python -m pip install mysql-connector-python

Před spuštěním upravte přihlašovací údaje v části NASTAVENÍ MYSQL.
MySQL server musí běžet a účet musí mít právo vytvářet databázi a tabulku.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error

# ===== NASTAVENÍ MYSQL =====
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "Admin123" 
DB_NAME = "knihovna"


def pripojeni(bez_databaze=False):
    parametry = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "connection_timeout": 5,
    }
    if not bez_databaze:
        parametry["database"] = DB_NAME
    return mysql.connector.connect(**parametry)


def priprav_databazi():
    """Při prvním spuštění vytvoří databázi a tabulku studenti."""
    spojeni = pripojeni(bez_databaze=True)
    try:
        kurzor = spojeni.cursor()
        try:
            kurzor.execute(
                "CREATE DATABASE IF NOT EXISTS skolni_system_IT3 "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        finally:
            kurzor.close()
    finally:
        spojeni.close()

    spojeni = pripojeni()
    try:
        kurzor = spojeni.cursor()
        try:
            kurzor.execute("""
                CREATE TABLE IF NOT EXISTS studenti (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    jmeno VARCHAR(80) NOT NULL,
                    prijmeni VARCHAR(80) NOT NULL,
                    trida VARCHAR(20) NOT NULL,
                    email VARCHAR(150) NOT NULL DEFAULT ''
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            spojeni.commit()
        finally:
            kurzor.close()
    finally:
        spojeni.close()


class SkolniSystem(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Školní systém – evidence studentů")
        self.geometry("850x530")
        self.minsize(720, 450)
        self.vybrane_id = None

        hlavni = ttk.Frame(self, padding=16)
        hlavni.pack(fill="both", expand=True)
        ttk.Label(hlavni, text="Evidence studentů", font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 12))

        formular = ttk.LabelFrame(hlavni, text="Údaje studenta", padding=12)
        formular.pack(fill="x")
        self.pole = {}
        for radek, (klic, popisek) in enumerate([
            ("jmeno", "Jméno"),
            ("prijmeni", "Příjmení"),
            ("trida", "Třída"),
            ("email", "E-mail"),
        ]):
            ttk.Label(formular, text=popisek + ":").grid(row=radek // 2, column=(radek % 2) * 2, sticky="w", padx=(0, 8), pady=6)
            vstup = ttk.Entry(formular, width=30)
            vstup.grid(row=radek // 2, column=(radek % 2) * 2 + 1, sticky="ew", padx=(0, 20), pady=6)
            self.pole[klic] = vstup
        formular.columnconfigure(1, weight=1)
        formular.columnconfigure(3, weight=1)

        tlacitka = ttk.Frame(hlavni)
        tlacitka.pack(fill="x", pady=12)
        ttk.Button(tlacitka, text="Přidat studenta", command=self.pridat).pack(side="left", padx=(0, 8))
        ttk.Button(tlacitka, text="Upravit vybraného", command=self.upravit).pack(side="left", padx=(0, 8))
        ttk.Button(tlacitka, text="Smazat vybraného", command=self.smazat).pack(side="left", padx=(0, 8))
        ttk.Button(tlacitka, text="Vyčistit formulář", command=self.vycistit).pack(side="left", padx=(0, 8))
        ttk.Button(tlacitka, text="Obnovit seznam", command=self.nacist).pack(side="right")

        tabulka_frame = ttk.Frame(hlavni)
        tabulka_frame.pack(fill="both", expand=True)
        sloupce = ("id", "jmeno", "prijmeni", "trida", "email")
        self.tabulka = ttk.Treeview(tabulka_frame, columns=sloupce, show="headings", selectmode="browse")
        for klic, nadpis, sirka in [
            ("id", "ID", 55), ("jmeno", "Jméno", 140),
            ("prijmeni", "Příjmení", 160), ("trida", "Třída", 90),
            ("email", "E-mail", 230),
        ]:
            self.tabulka.heading(klic, text=nadpis)
            self.tabulka.column(klic, width=sirka, minwidth=50)
        posuvnik = ttk.Scrollbar(tabulka_frame, orient="vertical", command=self.tabulka.yview)
        self.tabulka.configure(yscrollcommand=posuvnik.set)
        self.tabulka.pack(side="left", fill="both", expand=True)
        posuvnik.pack(side="right", fill="y")
        self.tabulka.bind("<<TreeviewSelect>>", self.vybrat)

        self.stav = tk.StringVar(value="Připraveno")
        ttk.Label(hlavni, textvariable=self.stav).pack(anchor="w", pady=(8, 0))
        self.nacist()

    def sql(self, prikaz, parametry=(), vratit=False):
        spojeni = pripojeni()
        try:
            kurzor = spojeni.cursor()
            try:
                kurzor.execute(prikaz, parametry)
                if vratit:
                    return kurzor.fetchall()
                spojeni.commit()
            finally:
                kurzor.close()
        finally:
            spojeni.close()

    def data_formulare(self):
        hodnoty = tuple(self.pole[k].get().strip() for k in ("jmeno", "prijmeni", "trida", "email"))
        if not all(hodnoty[:3]):
            messagebox.showwarning("Chybějící údaje", "Vyplňte jméno, příjmení a třídu.")
            return None
        if any(len(hodnoty[i]) > limit for i, limit in enumerate((80, 80, 20, 150))):
            messagebox.showwarning("Příliš dlouhý údaj", "Zkraťte zadané údaje.")
            return None
        return hodnoty

    def nacist(self):
        try:
            radky = self.sql(
                "SELECT id, jmeno, prijmeni, trida, email FROM studenti ORDER BY prijmeni, jmeno, id",
                vratit=True,
            )
            for polozka in self.tabulka.get_children():
                self.tabulka.delete(polozka)
            for radek in radky:
                self.tabulka.insert("", "end", values=radek)
            self.stav.set(f"Načteno studentů: {len(radky)}")
        except Error as chyba:
            messagebox.showerror("Chyba MySQL", str(chyba))
            self.stav.set("Nepodařilo se načíst data")

    def pridat(self):
        data = self.data_formulare()
        if data is None:
            return
        try:
            self.sql(
                "INSERT INTO studenti (jmeno, prijmeni, trida, email) VALUES (%s, %s, %s, %s)", data
            )
            self.vycistit()
            self.nacist()
        except Error as chyba:
            messagebox.showerror("Chyba MySQL", str(chyba))

    def upravit(self):
        if self.vybrane_id is None:
            messagebox.showinfo("Výběr", "Nejdříve vyberte studenta v tabulce.")
            return
        data = self.data_formulare()
        if data is None:
            return
        try:
            self.sql(
                "UPDATE studenti SET jmeno=%s, prijmeni=%s, trida=%s, email=%s WHERE id=%s",
                data + (self.vybrane_id,),
            )
            self.vycistit()
            self.nacist()
        except Error as chyba:
            messagebox.showerror("Chyba MySQL", str(chyba))

    def smazat(self):
        if self.vybrane_id is None:
            messagebox.showinfo("Výběr", "Nejdříve vyberte studenta v tabulce.")
            return
        if not messagebox.askyesno("Potvrzení", "Opravdu chcete smazat vybraného studenta?"):
            return
        try:
            self.sql("DELETE FROM studenti WHERE id=%s", (self.vybrane_id,))
            self.vycistit()
            self.nacist()
        except Error as chyba:
            messagebox.showerror("Chyba MySQL", str(chyba))

    def vybrat(self, _udalost=None):
        vyber = self.tabulka.selection()
        if not vyber:
            return
        hodnoty = self.tabulka.item(vyber[0], "values")
        self.vybrane_id = int(hodnoty[0])
        for klic, hodnota in zip(("jmeno", "prijmeni", "trida", "email"), hodnoty[1:]):
            self.pole[klic].delete(0, tk.END)
            self.pole[klic].insert(0, hodnota)

    def vycistit(self):
        self.vybrane_id = None
        for pole in self.pole.values():
            pole.delete(0, tk.END)
        for polozka in self.tabulka.selection():
            self.tabulka.selection_remove(polozka)


if __name__ == "__main__":
    try:
        priprav_databazi()
    except Error as chyba:
        pomocne_okno = tk.Tk()
        pomocne_okno.withdraw()
        messagebox.showerror(
            "Nelze se připojit k MySQL",
            "Zkontrolujte spuštěný MySQL server a nastavení DB_HOST, DB_USER a DB_PASSWORD.\n\n"
            + str(chyba),
        )
        pomocne_okno.destroy()
    else:
        aplikace = SkolniSystem()
        aplikace.mainloop()
