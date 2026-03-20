import sqlite3
import requests
import json
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

URL = "https://www.cbr-xml-daily.ru/daily_json.js"
DB_FILE = "currency_groups.db"

class CurrencyDatabase:
    
    def __init__(self, db_name=DB_FILE):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()
    
    def create_table(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS currency_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_name TEXT NOT NULL UNIQUE,
                currencies TEXT NOT NULL
            )
        ''')
        self.conn.commit()
    
    def load_groups(self):
        self.cursor.execute('SELECT group_name, currencies FROM currency_groups')
        rows = self.cursor.fetchall()
        groups = {}
        for group_name, currencies_json in rows:
            groups[group_name] = json.loads(currencies_json)
        return groups
    
    def save_group(self, group_name, currencies_list):
        currencies_json = json.dumps(currencies_list, ensure_ascii=False)
        self.cursor.execute('''
            INSERT OR REPLACE INTO currency_groups (group_name, currencies)
            VALUES (?, ?)
        ''', (group_name, currencies_json))
        self.conn.commit()
    
    def delete_group(self, group_name):
        self.cursor.execute('DELETE FROM currency_groups WHERE group_name = ?', (group_name,))
        self.conn.commit()
    
    def update_group(self, group_name, currencies_list):
        self.save_group(group_name, currencies_list)
    
    def close(self):
        self.conn.close()

class CurrencyMonitorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Мониторинг курсов валют")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        self.currencies = {}
        self.groups = {}
        
        self.db = CurrencyDatabase()
        
        self.create_widgets()
        
        self.load_initial_data()
        
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        title_frame = ttk.Frame(main_frame)
        title_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="МОНИТОРИНГ КУРСОВ ВАЛЮТ", 
                                font=('Arial', 16, 'bold'))
        title_label.pack(side=tk.LEFT)
        
        self.update_button = ttk.Button(title_frame, text="Обновить данные", 
                                       command=self.update_currency_data)
        self.update_button.pack(side=tk.RIGHT)
        
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.all_currencies_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.all_currencies_frame, text="Все валюты")
        self.create_all_currencies_tab()
        
        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text="Поиск валюты")
        self.create_search_tab()
        
        self.groups_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.groups_frame, text="Управление группами")
        self.create_groups_tab()
        
        self.view_groups_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.view_groups_frame, text="Просмотр групп")
        self.create_view_groups_tab()
        
        self.status_bar = ttk.Label(main_frame, text="Готов к работе", 
                                    relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
    def create_all_currencies_tab(self):
        search_frame = ttk.Frame(self.all_currencies_frame)
        search_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.filter_currencies())
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        
        columns = ('code', 'name', 'nominal', 'rate', 'change')
        self.currencies_tree = ttk.Treeview(self.all_currencies_frame, columns=columns, 
                                            show='headings', height=20)
        
        self.currencies_tree.heading('code', text='Код')
        self.currencies_tree.heading('name', text='Валюта')
        self.currencies_tree.heading('nominal', text='Номинал')
        self.currencies_tree.heading('rate', text='Курс (₽)')
        self.currencies_tree.heading('change', text='Изменение')
        
        self.currencies_tree.column('code', width=80)
        self.currencies_tree.column('name', width=300)
        self.currencies_tree.column('nominal', width=80)
        self.currencies_tree.column('rate', width=120)
        self.currencies_tree.column('change', width=120)
        
        scrollbar = ttk.Scrollbar(self.all_currencies_frame, orient=tk.VERTICAL, 
                                 command=self.currencies_tree.yview)
        self.currencies_tree.configure(yscrollcommand=scrollbar.set)
        
        self.currencies_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
        
    def create_search_tab(self):
        input_frame = ttk.Frame(self.search_frame)
        input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(input_frame, text="Код валюты:").pack(side=tk.LEFT, padx=5)
        self.search_code_var = tk.StringVar()
        search_code_entry = ttk.Entry(input_frame, textvariable=self.search_code_var, width=10)
        search_code_entry.pack(side=tk.LEFT, padx=5)
        
        search_button = ttk.Button(input_frame, text="Поиск", command=self.search_currency)
        search_button.pack(side=tk.LEFT, padx=5)
        
        self.search_result_text = scrolledtext.ScrolledText(self.search_frame, wrap=tk.WORD,
                                                            height=20, font=('Courier', 10))
        self.search_result_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
    def create_groups_tab(self):
        control_frame = ttk.LabelFrame(self.groups_frame, text="Управление группами", padding="5")
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        create_frame = ttk.Frame(control_frame)
        create_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(create_frame, text="Название группы:").pack(side=tk.LEFT, padx=5)
        self.group_name_var = tk.StringVar()
        group_name_entry = ttk.Entry(create_frame, textvariable=self.group_name_var, width=20)
        group_name_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(create_frame, text="Коды валют (через пробел):").pack(side=tk.LEFT, padx=5)
        self.group_codes_var = tk.StringVar()
        group_codes_entry = ttk.Entry(create_frame, textvariable=self.group_codes_var, width=30)
        group_codes_entry.pack(side=tk.LEFT, padx=5)
        
        create_button = ttk.Button(create_frame, text="Создать группу", command=self.create_group)
        create_button.pack(side=tk.LEFT, padx=5)
        
        edit_frame = ttk.LabelFrame(self.groups_frame, text="Редактирование группы", padding="5")
        edit_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(edit_frame, text="Выберите группу:").pack(side=tk.LEFT, padx=5)
        self.edit_group_var = tk.StringVar()
        self.edit_group_combo = ttk.Combobox(edit_frame, textvariable=self.edit_group_var, width=20)
        self.edit_group_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(edit_frame, text="Коды для добавления:").pack(side=tk.LEFT, padx=5)
        self.add_codes_var = tk.StringVar()
        add_codes_entry = ttk.Entry(edit_frame, textvariable=self.add_codes_var, width=30)
        add_codes_entry.pack(side=tk.LEFT, padx=5)
        
        add_button = ttk.Button(edit_frame, text="Добавить", command=self.add_to_group)
        add_button.pack(side=tk.LEFT, padx=2)
        
        remove_button = ttk.Button(edit_frame, text="Удалить выбранную", command=self.remove_from_group)
        remove_button.pack(side=tk.LEFT, padx=2)
        
        list_frame = ttk.LabelFrame(self.groups_frame, text="Валюты в группе", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('code', 'name')
        self.group_currencies_tree = ttk.Treeview(list_frame, columns=columns, 
                                                  show='headings', height=10)
        self.group_currencies_tree.heading('code', text='Код')
        self.group_currencies_tree.heading('name', text='Название')
        self.group_currencies_tree.column('code', width=100)
        self.group_currencies_tree.column('name', width=400)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, 
                                 command=self.group_currencies_tree.yview)
        self.group_currencies_tree.configure(yscrollcommand=scrollbar.set)
        
        self.group_currencies_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.edit_group_combo.bind('<<ComboboxSelected>>', self.on_group_selected)
        
    def create_view_groups_tab(self):
        select_frame = ttk.Frame(self.view_groups_frame)
        select_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(select_frame, text="Выберите группу:").pack(side=tk.LEFT, padx=5)
        self.view_group_var = tk.StringVar()
        self.view_group_combo = ttk.Combobox(select_frame, textvariable=self.view_group_var, width=20)
        self.view_group_combo.pack(side=tk.LEFT, padx=5)
        
        view_button = ttk.Button(select_frame, text="Показать курсы", command=self.view_group_rates)
        view_button.pack(side=tk.LEFT, padx=5)
        
        columns = ('code', 'name', 'nominal', 'rate', 'change')
        self.group_rates_tree = ttk.Treeview(self.view_groups_frame, columns=columns, 
                                            show='headings', height=15)
        
        self.group_rates_tree.heading('code', text='Код')
        self.group_rates_tree.heading('name', text='Валюта')
        self.group_rates_tree.heading('nominal', text='Номинал')
        self.group_rates_tree.heading('rate', text='Курс (₽)')
        self.group_rates_tree.heading('change', text='Изменение')
        
        self.group_rates_tree.column('code', width=80)
        self.group_rates_tree.column('name', width=300)
        self.group_rates_tree.column('nominal', width=80)
        self.group_rates_tree.column('rate', width=120)
        self.group_rates_tree.column('change', width=120)
        
        scrollbar = ttk.Scrollbar(self.view_groups_frame, orient=tk.VERTICAL, 
                                 command=self.group_rates_tree.yview)
        self.group_rates_tree.configure(yscrollcommand=scrollbar.set)
        
        self.group_rates_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
        
    def load_initial_data(self):
        self.update_currency_data()
        self.load_groups()
        self.update_group_lists()
        
    def update_currency_data(self):
        try:
            self.status_bar.config(text="Загрузка данных с сайта ЦБ РФ...")
            self.root.update()
            
            response = requests.get(URL, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.currencies = data['Valute']
            
            self.status_bar.config(text=f"Данные загружены: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            self.update_currencies_display()
            messagebox.showinfo("Успех", "Данные о курсах валют успешно обновлены!")
            
        except Exception as e:
            self.status_bar.config(text="Ошибка загрузки данных")
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные: {e}")
    
    def update_currencies_display(self):
        for item in self.currencies_tree.get_children():
            self.currencies_tree.delete(item)
        
        search_text = self.search_var.get().lower()
        
        for code, info in sorted(self.currencies.items()):
            if search_text and search_text not in code.lower() and search_text not in info['Name'].lower():
                continue
                
            rate = info['Value'] / info['Nominal']
            change = info['Value'] - info['Previous']
            change_symbol = "▲" if change > 0 else "▼" if change < 0 else "•"
            change_text = f"{change_symbol} {abs(change):.4f}"
            
            tags = ()
            if change > 0:
                tags = ('positive',)
            elif change < 0:
                tags = ('negative',)
            
            self.currencies_tree.insert('', tk.END, values=(
                code, info['Name'], info['Nominal'], f"{rate:.4f}", change_text
            ), tags=tags)
        
        self.currencies_tree.tag_configure('positive', foreground='green')
        self.currencies_tree.tag_configure('negative', foreground='red')
    
    def filter_currencies(self):
        self.update_currencies_display()
    
    def search_currency(self):
        code = self.search_code_var.get().strip().upper()
        
        if not code:
            messagebox.showwarning("Предупреждение", "Введите код валюты")
            return
        
        if code in self.currencies:
            info = self.currencies[code]
            rate = info['Value'] / info['Nominal']
            change = info['Value'] - info['Previous']
            change_percent = (change / info['Previous']) * 100 if info['Previous'] != 0 else 0
            
            result = f"""
╔{'═'*50}╗
║ {info['Name']} ({code}){' '*(45-len(info['Name'])-len(code)-2)}║
╠{'═'*50}╣
║ Номинал: {info['Nominal']}
║ Курс: {info['Value']:.4f} ₽ за {info['Nominal']} {info['Name']}
║ Курс за 1 единицу: {rate:.4f} ₽
║ Изменение: {'▲' if change > 0 else '▼' if change < 0 else '•'} {abs(change):.4f} ₽ ({change_percent:+.2f}%)
╚{'═'*50}╝
"""
            self.search_result_text.delete(1.0, tk.END)
            self.search_result_text.insert(1.0, result)
        else:
            messagebox.showerror("Ошибка", f"Валюта с кодом '{code}' не найдена")
    
    def load_groups(self):
        self.groups = self.db.load_groups()
    
    def save_groups(self):
        try:
            for group_name, currencies_list in self.groups.items():
                self.db.save_group(group_name, currencies_list)
            self.status_bar.config(text="Группы сохранены в базу данных")
            return True
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить группы: {e}")
            return False
    
    def update_group_lists(self):
        group_names = list(self.groups.keys())
        self.edit_group_combo['values'] = group_names
        self.view_group_combo['values'] = group_names
    
    def create_group(self):
        group_name = self.group_name_var.get().strip()
        codes = self.group_codes_var.get().strip().upper().split()
        
        if not group_name:
            messagebox.showwarning("Предупреждение", "Введите название группы")
            return
        
        if group_name in self.groups:
            messagebox.showwarning("Предупреждение", f"Группа '{group_name}' уже существует")
            return
        
        valid_codes = []
        invalid_codes = []
        
        for code in codes:
            if code in self.currencies:
                valid_codes.append(code)
            else:
                invalid_codes.append(code)
        
        if invalid_codes:
            messagebox.showwarning("Предупреждение", f"Следующие коды не найдены: {', '.join(invalid_codes)}")
        
        if valid_codes:
            self.groups[group_name] = valid_codes
            if self.save_groups():
                self.update_group_lists()
                self.group_name_var.set("")
                self.group_codes_var.set("")
                messagebox.showinfo("Успех", f"Группа '{group_name}' создана с {len(valid_codes)} валютами")
    
    def on_group_selected(self, event):
        group_name = self.edit_group_var.get()
        if group_name in self.groups:
            for item in self.group_currencies_tree.get_children():
                self.group_currencies_tree.delete(item)
            
            for code in self.groups[group_name]:
                if code in self.currencies:
                    self.group_currencies_tree.insert('', tk.END, values=(code, self.currencies[code]['Name']))
    
    def add_to_group(self):
        group_name = self.edit_group_var.get()
        codes = self.add_codes_var.get().strip().upper().split()
        
        if not group_name:
            messagebox.showwarning("Предупреждение", "Выберите группу")
            return
        
        if group_name not in self.groups:
            messagebox.showerror("Ошибка", f"Группа '{group_name}' не найдена")
            return
        
        added = []
        for code in codes:
            if code in self.currencies and code not in self.groups[group_name]:
                self.groups[group_name].append(code)
                added.append(code)
            elif code not in self.currencies:
                messagebox.showwarning("Предупреждение", f"Валюта '{code}' не найдена")
        
        if added:
            if self.save_groups():
                self.on_group_selected(None)
                self.add_codes_var.set("")
                messagebox.showinfo("Успех", f"Добавлено валют: {len(added)}")
    
    def remove_from_group(self):
        group_name = self.edit_group_var.get()
        selected = self.group_currencies_tree.selection()
        
        if not group_name:
            messagebox.showwarning("Предупреждение", "Выберите группу")
            return
        
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите валюту для удаления")
            return
        
        for item in selected:
            code = self.group_currencies_tree.item(item)['values'][0]
            if code in self.groups[group_name]:
                self.groups[group_name].remove(code)
        
        if self.save_groups():
            self.on_group_selected(None)
            messagebox.showinfo("Успех", "Выбранные валюты удалены из группы")
    
    def view_group_rates(self):
        group_name = self.view_group_var.get()
        
        if not group_name:
            messagebox.showwarning("Предупреждение", "Выберите группу")
            return
        
        if group_name not in self.groups:
            messagebox.showerror("Ошибка", f"Группа '{group_name}' не найдена")
            return
        
        for item in self.group_rates_tree.get_children():
            self.group_rates_tree.delete(item)
        
        total_change = 0
        valid_count = 0
        
        for code in self.groups[group_name]:
            if code in self.currencies:
                info = self.currencies[code]
                rate = info['Value'] / info['Nominal']
                change = info['Value'] - info['Previous']
                total_change += change
                valid_count += 1
                
                change_symbol = "▲" if change > 0 else "▼" if change < 0 else "•"
                change_text = f"{change_symbol} {change:+.4f}"
                
                tags = ()
                if change > 0:
                    tags = ('positive',)
                elif change < 0:
                    tags = ('negative',)
                
                self.group_rates_tree.insert('', tk.END, values=(
                    code, info['Name'], info['Nominal'], f"{rate:.4f}", change_text
                ), tags=tags)
        
        if valid_count > 0:
            self.group_rates_tree.tag_configure('positive', foreground='green')
            self.group_rates_tree.tag_configure('negative', foreground='red')
            self.status_bar.config(text=f"Среднее изменение по группе: {total_change/valid_count:+.4f} ₽")
        
        self.notebook.select(self.view_groups_frame)
    
    def __del__(self):
        if hasattr(self, 'db'):
            self.db.close()

def main():
    root = tk.Tk()
    app = CurrencyMonitorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()