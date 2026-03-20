import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
from tkinter import StringVar, IntVar, DoubleVar
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class AlcoholicDrink:
    id: Optional[int]
    name: str
    strength: float
    price: float
    quantity: float
    unit: str

@dataclass
class Ingredient:
    id: Optional[int]
    name: str
    quantity: float
    unit: str

@dataclass
class Cocktail:
    id: Optional[int]
    name: str
    price: float
    ingredients: List[tuple]
    alcohol_strength: float = 0.0

class DrinkDatabase:
    
    def __init__(self, db_name="drink_bar.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alcoholic_drinks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                strength REAL NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS cocktails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                price REAL NOT NULL,
                strength REAL NOT NULL
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS cocktail_ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cocktail_id INTEGER NOT NULL,
                ingredient_type TEXT NOT NULL,
                ingredient_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (cocktail_id) REFERENCES cocktails(id)
            )
        ''')
        
        self.conn.commit()
    
    def add_alcoholic_drink(self, drink: AlcoholicDrink):
        self.cursor.execute('''
            INSERT INTO alcoholic_drinks (name, strength, price, quantity, unit)
            VALUES (?, ?, ?, ?, ?)
        ''', (drink.name, drink.strength, drink.price, drink.quantity, drink.unit))
        self.conn.commit()
    
    def get_all_alcoholic_drinks(self) -> List[AlcoholicDrink]:
        self.cursor.execute('SELECT * FROM alcoholic_drinks ORDER BY name')
        rows = self.cursor.fetchall()
        return [AlcoholicDrink(id=r[0], name=r[1], strength=r[2], price=r[3], quantity=r[4], unit=r[5]) for r in rows]
    
    def update_alcoholic_quantity(self, drink_id: int, quantity: float):
        self.cursor.execute('UPDATE alcoholic_drinks SET quantity = ? WHERE id = ?', (quantity, drink_id))
        self.conn.commit()
    
    def get_alcoholic_by_id(self, drink_id: int) -> Optional[AlcoholicDrink]:
        self.cursor.execute('SELECT * FROM alcoholic_drinks WHERE id = ?', (drink_id,))
        row = self.cursor.fetchone()
        if row:
            return AlcoholicDrink(id=row[0], name=row[1], strength=row[2], price=row[3], quantity=row[4], unit=row[5])
        return None
    
    def add_ingredient(self, ingredient: Ingredient):
        self.cursor.execute('''
            INSERT INTO ingredients (name, quantity, unit)
            VALUES (?, ?, ?)
        ''', (ingredient.name, ingredient.quantity, ingredient.unit))
        self.conn.commit()
    
    def get_all_ingredients(self) -> List[Ingredient]:
        self.cursor.execute('SELECT * FROM ingredients ORDER BY name')
        rows = self.cursor.fetchall()
        return [Ingredient(id=r[0], name=r[1], quantity=r[2], unit=r[3]) for r in rows]
    
    def update_ingredient_quantity(self, ingredient_id: int, quantity: float):
        self.cursor.execute('UPDATE ingredients SET quantity = ? WHERE id = ?', (quantity, ingredient_id))
        self.conn.commit()
    
    def get_ingredient_by_id(self, ingredient_id: int) -> Optional[Ingredient]:
        self.cursor.execute('SELECT * FROM ingredients WHERE id = ?', (ingredient_id,))
        row = self.cursor.fetchone()
        if row:
            return Ingredient(id=row[0], name=row[1], quantity=row[2], unit=row[3])
        return None
    
    def add_cocktail(self, cocktail: Cocktail):
        self.cursor.execute('''
            INSERT INTO cocktails (name, price, strength)
            VALUES (?, ?, ?)
        ''', (cocktail.name, cocktail.price, cocktail.alcohol_strength))
        cocktail_id = self.cursor.lastrowid
        
        for ing_type, ing_id, quantity in cocktail.ingredients:
            self.cursor.execute('''
                INSERT INTO cocktail_ingredients (cocktail_id, ingredient_type, ingredient_id, quantity)
                VALUES (?, ?, ?, ?)
            ''', (cocktail_id, ing_type, ing_id, quantity))
        
        self.conn.commit()
    
    def get_all_cocktails(self) -> List[Cocktail]:
        self.cursor.execute('SELECT * FROM cocktails ORDER BY name')
        rows = self.cursor.fetchall()
        cocktails = []
        
        for row in rows:
            self.cursor.execute('''
                SELECT ingredient_type, ingredient_id, quantity 
                FROM cocktail_ingredients 
                WHERE cocktail_id = ?
            ''', (row[0],))
            ingredients = [(r[0], r[1], r[2]) for r in self.cursor.fetchall()]
            
            cocktails.append(Cocktail(
                id=row[0],
                name=row[1],
                price=row[2],
                alcohol_strength=row[3],
                ingredients=ingredients
            ))
        
        return cocktails
    
    def get_cocktail_by_id(self, cocktail_id: int) -> Optional[Cocktail]:
        self.cursor.execute('SELECT * FROM cocktails WHERE id = ?', (cocktail_id,))
        row = self.cursor.fetchone()
        if row:
            self.cursor.execute('''
                SELECT ingredient_type, ingredient_id, quantity 
                FROM cocktail_ingredients 
                WHERE cocktail_id = ?
            ''', (cocktail_id,))
            ingredients = [(r[0], r[1], r[2]) for r in self.cursor.fetchall()]
            
            return Cocktail(
                id=row[0],
                name=row[1],
                price=row[2],
                alcohol_strength=row[3],
                ingredients=ingredients
            )
        return None
    
    def calculate_cocktail_strength(self, cocktail: Cocktail) -> float:
        total_alcohol = 0.0
        total_volume = 0.0
        
        for ing_type, ing_id, quantity in cocktail.ingredients:
            if ing_type == 'alcohol':
                drink = self.get_alcoholic_by_id(ing_id)
                if drink:
                    total_alcohol += quantity * (drink.strength / 100)
                    total_volume += quantity
            else:
                total_volume += quantity
        
        if total_volume > 0:
            return (total_alcohol / total_volume) * 100
        return 0.0
    
    def update_cocktail_strength(self, cocktail_id: int, strength: float):
        self.cursor.execute('UPDATE cocktails SET strength = ? WHERE id = ?', (strength, cocktail_id))
        self.conn.commit()
    
    def sell_cocktail(self, cocktail_id: int) -> bool:
        cocktail = self.get_cocktail_by_id(cocktail_id)
        if not cocktail:
            return False
        
        for ing_type, ing_id, quantity in cocktail.ingredients:
            if ing_type == 'alcohol':
                drink = self.get_alcoholic_by_id(ing_id)
                if not drink or drink.quantity < quantity:
                    return False
            else:
                ingredient = self.get_ingredient_by_id(ing_id)
                if not ingredient or ingredient.quantity < quantity:
                    return False
        
        for ing_type, ing_id, quantity in cocktail.ingredients:
            if ing_type == 'alcohol':
                drink = self.get_alcoholic_by_id(ing_id)
                new_quantity = drink.quantity - quantity
                self.update_alcoholic_quantity(ing_id, new_quantity)
            else:
                ingredient = self.get_ingredient_by_id(ing_id)
                new_quantity = ingredient.quantity - quantity
                self.update_ingredient_quantity(ing_id, new_quantity)
        
        self.conn.commit()
        return True
    
    def sell_alcoholic_drink(self, drink_id: int, quantity: float) -> bool:
        drink = self.get_alcoholic_by_id(drink_id)
        if not drink or drink.quantity < quantity:
            return False
        
        new_quantity = drink.quantity - quantity
        self.update_alcoholic_quantity(drink_id, new_quantity)
        return True
    
    def restock_alcoholic(self, drink_id: int, quantity: float):
        drink = self.get_alcoholic_by_id(drink_id)
        if drink:
            new_quantity = drink.quantity + quantity
            self.update_alcoholic_quantity(drink_id, new_quantity)
    
    def restock_ingredient(self, ingredient_id: int, quantity: float):
        ingredient = self.get_ingredient_by_id(ingredient_id)
        if ingredient:
            new_quantity = ingredient.quantity + quantity
            self.update_ingredient_quantity(ingredient_id, new_quantity)
    
    def close(self):
        self.conn.close()

class DrinkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("I Love Drink - Управление баром")
        self.root.geometry("1100x700")
        
        self.db = DrinkDatabase()
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.create_alcohol_tab()
        self.create_ingredients_tab()
        self.create_cocktails_tab()
        self.create_sales_tab()
        self.create_restock_tab()
        
        self.refresh_all()
    
    def create_alcohol_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Алкогольные напитки")
        
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(pady=5)
        
        ttk.Button(btn_frame, text="Добавить напиток", command=self.add_alcohol_window).pack(side=tk.LEFT, padx=5)
        
        columns = ('id', 'name', 'strength', 'price', 'quantity', 'unit')
        self.alcohol_tree = ttk.Treeview(tab, columns=columns, show='headings', height=15)
        
        self.alcohol_tree.heading('id', text='ID')
        self.alcohol_tree.heading('name', text='Название')
        self.alcohol_tree.heading('strength', text='Крепость (%)')
        self.alcohol_tree.heading('price', text='Цена')
        self.alcohol_tree.heading('quantity', text='Остаток')
        self.alcohol_tree.heading('unit', text='Ед.')
        
        self.alcohol_tree.column('id', width=50)
        self.alcohol_tree.column('name', width=200)
        self.alcohol_tree.column('strength', width=100)
        self.alcohol_tree.column('price', width=100)
        self.alcohol_tree.column('quantity', width=100)
        self.alcohol_tree.column('unit', width=50)
        
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=self.alcohol_tree.yview)
        self.alcohol_tree.configure(yscrollcommand=scrollbar.set)
        
        self.alcohol_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
    
    def create_ingredients_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Ингредиенты")
        
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(pady=5)
        
        ttk.Button(btn_frame, text="Добавить ингредиент", command=self.add_ingredient_window).pack(side=tk.LEFT, padx=5)
        
        columns = ('id', 'name', 'quantity', 'unit')
        self.ingredient_tree = ttk.Treeview(tab, columns=columns, show='headings', height=15)
        
        self.ingredient_tree.heading('id', text='ID')
        self.ingredient_tree.heading('name', text='Название')
        self.ingredient_tree.heading('quantity', text='Остаток')
        self.ingredient_tree.heading('unit', text='Ед.')
        
        self.ingredient_tree.column('id', width=50)
        self.ingredient_tree.column('name', width=300)
        self.ingredient_tree.column('quantity', width=100)
        self.ingredient_tree.column('unit', width=80)
        
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=self.ingredient_tree.yview)
        self.ingredient_tree.configure(yscrollcommand=scrollbar.set)
        
        self.ingredient_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
    
    def create_cocktails_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Коктейли")
        
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(pady=5)
        
        ttk.Button(btn_frame, text="Добавить коктейль", command=self.add_cocktail_window).pack(side=tk.LEFT, padx=5)
        
        columns = ('id', 'name', 'strength', 'price')
        self.cocktail_tree = ttk.Treeview(tab, columns=columns, show='headings', height=15)
        
        self.cocktail_tree.heading('id', text='ID')
        self.cocktail_tree.heading('name', text='Название')
        self.cocktail_tree.heading('strength', text='Крепость (%)')
        self.cocktail_tree.heading('price', text='Цена')
        
        self.cocktail_tree.column('id', width=50)
        self.cocktail_tree.column('name', width=250)
        self.cocktail_tree.column('strength', width=150)
        self.cocktail_tree.column('price', width=150)
        
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=self.cocktail_tree.yview)
        self.cocktail_tree.configure(yscrollcommand=scrollbar.set)
        
        self.cocktail_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
    
    def create_sales_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Продажи")
        
        group1 = ttk.LabelFrame(tab, text="Продажа коктейлей", padding=10)
        group1.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(group1, text="Выберите коктейль:").grid(row=0, column=0, padx=5, pady=5)
        self.sale_cocktail_combo = ttk.Combobox(group1, width=30)
        self.sale_cocktail_combo.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Button(group1, text="Продать", command=self.sell_cocktail).grid(row=0, column=2, padx=5, pady=5)
        
        group2 = ttk.LabelFrame(tab, text="Продажа алкогольных напитков", padding=10)
        group2.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(group2, text="Выберите напиток:").grid(row=0, column=0, padx=5, pady=5)
        self.sale_alcohol_combo = ttk.Combobox(group2, width=30)
        self.sale_alcohol_combo.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(group2, text="Количество:").grid(row=1, column=0, padx=5, pady=5)
        self.sale_quantity_var = DoubleVar()
        ttk.Entry(group2, textvariable=self.sale_quantity_var, width=15).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Button(group2, text="Продать", command=self.sell_alcohol).grid(row=1, column=2, padx=5, pady=5)
    
    def create_restock_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Пополнение запасов")
        
        group1 = ttk.LabelFrame(tab, text="Пополнение алкогольных напитков", padding=10)
        group1.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(group1, text="Выберите напиток:").grid(row=0, column=0, padx=5, pady=5)
        self.restock_alcohol_combo = ttk.Combobox(group1, width=30)
        self.restock_alcohol_combo.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(group1, text="Количество:").grid(row=1, column=0, padx=5, pady=5)
        self.restock_alcohol_quantity = DoubleVar()
        ttk.Entry(group1, textvariable=self.restock_alcohol_quantity, width=15).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Button(group1, text="Пополнить", command=self.restock_alcohol).grid(row=1, column=2, padx=5, pady=5)
        
        group2 = ttk.LabelFrame(tab, text="Пополнение ингредиентов", padding=10)
        group2.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(group2, text="Выберите ингредиент:").grid(row=0, column=0, padx=5, pady=5)
        self.restock_ingredient_combo = ttk.Combobox(group2, width=30)
        self.restock_ingredient_combo.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(group2, text="Количество:").grid(row=1, column=0, padx=5, pady=5)
        self.restock_ingredient_quantity = DoubleVar()
        ttk.Entry(group2, textvariable=self.restock_ingredient_quantity, width=15).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Button(group2, text="Пополнить", command=self.restock_ingredient).grid(row=1, column=2, padx=5, pady=5)
    
    def refresh_all(self):
        self.refresh_alcohol()
        self.refresh_ingredients()
        self.refresh_cocktails()
        self.refresh_combos()
    
    def refresh_alcohol(self):
        for item in self.alcohol_tree.get_children():
            self.alcohol_tree.delete(item)
        
        drinks = self.db.get_all_alcoholic_drinks()
        for drink in drinks:
            self.alcohol_tree.insert('', tk.END, values=(
                drink.id, drink.name, drink.strength, drink.price, drink.quantity, drink.unit
            ))
    
    def refresh_ingredients(self):
        for item in self.ingredient_tree.get_children():
            self.ingredient_tree.delete(item)
        
        ingredients = self.db.get_all_ingredients()
        for ing in ingredients:
            self.ingredient_tree.insert('', tk.END, values=(ing.id, ing.name, ing.quantity, ing.unit))
    
    def refresh_cocktails(self):
        for item in self.cocktail_tree.get_children():
            self.cocktail_tree.delete(item)
        
        cocktails = self.db.get_all_cocktails()
        for cocktail in cocktails:
            self.cocktail_tree.insert('', tk.END, values=(
                cocktail.id, cocktail.name, f"{cocktail.alcohol_strength:.1f}", cocktail.price
            ))
    
    def refresh_combos(self):
        drinks = self.db.get_all_alcoholic_drinks()
        drink_names = [f"{d.id} - {d.name}" for d in drinks]
        self.sale_alcohol_combo['values'] = drink_names
        self.restock_alcohol_combo['values'] = drink_names
        
        ingredients = self.db.get_all_ingredients()
        ing_names = [f"{i.id} - {i.name}" for i in ingredients]
        self.restock_ingredient_combo['values'] = ing_names
        
        cocktails = self.db.get_all_cocktails()
        cocktail_names = [f"{c.id} - {c.name}" for c in cocktails]
        self.sale_cocktail_combo['values'] = cocktail_names
    
    def add_alcohol_window(self):
        window = Toplevel(self.root)
        window.title("Добавить алкогольный напиток")
        window.geometry("400x350")
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        name_var = StringVar()
        strength_var = DoubleVar()
        price_var = DoubleVar()
        quantity_var = DoubleVar()
        unit_var = StringVar(value="л")
        
        ttk.Label(frame, text="Название:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=name_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Крепость (%):").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=strength_var, width=30).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Цена:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=price_var, width=30).grid(row=2, column=1, pady=5)
        
        ttk.Label(frame, text="Количество:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=quantity_var, width=30).grid(row=3, column=1, pady=5)
        
        ttk.Label(frame, text="Единица измерения:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Combobox(frame, textvariable=unit_var, values=["л", "шт"], width=27).grid(row=4, column=1, pady=5)
        
        def save():
            drink = AlcoholicDrink(
                id=None,
                name=name_var.get(),
                strength=strength_var.get(),
                price=price_var.get(),
                quantity=quantity_var.get(),
                unit=unit_var.get()
            )
            self.db.add_alcoholic_drink(drink)
            self.refresh_alcohol()
            self.refresh_combos()
            window.destroy()
            messagebox.showinfo("Успех", "Напиток добавлен")
        
        ttk.Button(frame, text="Сохранить", command=save).grid(row=5, column=0, columnspan=2, pady=20)
    
    def add_ingredient_window(self):
        window = Toplevel(self.root)
        window.title("Добавить ингредиент")
        window.geometry("400x300")
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        name_var = StringVar()
        quantity_var = DoubleVar()
        unit_var = StringVar(value="л")
        
        ttk.Label(frame, text="Название:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=name_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Количество:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=quantity_var, width=30).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Единица измерения:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Combobox(frame, textvariable=unit_var, values=["л", "кг", "шт", "мл"], width=27).grid(row=2, column=1, pady=5)
        
        def save():
            ingredient = Ingredient(
                id=None,
                name=name_var.get(),
                quantity=quantity_var.get(),
                unit=unit_var.get()
            )
            self.db.add_ingredient(ingredient)
            self.refresh_ingredients()
            self.refresh_combos()
            window.destroy()
            messagebox.showinfo("Успех", "Ингредиент добавлен")
        
        ttk.Button(frame, text="Сохранить", command=save).grid(row=3, column=0, columnspan=2, pady=20)
    
    def add_cocktail_window(self):
        window = Toplevel(self.root)
        window.title("Добавить коктейль")
        window.geometry("500x500")
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        name_var = StringVar()
        price_var = DoubleVar()
        
        ttk.Label(frame, text="Название коктейля:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=name_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Цена:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=price_var, width=30).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Состав коктейля:", font=('Arial', 10, 'bold')).grid(row=2, column=0, columnspan=2, pady=10)
        
        ingredients_list = []
        
        def add_ingredient():
            ing_window = Toplevel(window)
            ing_window.title("Добавить ингредиент")
            ing_window.geometry("400x250")
            ing_window.grab_set()
            
            ing_frame = ttk.Frame(ing_window, padding="20")
            ing_frame.pack(fill=tk.BOTH, expand=True)
            
            type_var = StringVar(value="alcohol")
            item_id_var = StringVar()
            quantity_var = DoubleVar()
            
            ttk.Label(ing_frame, text="Тип:").grid(row=0, column=0, sticky=tk.W, pady=5)
            type_combo = ttk.Combobox(ing_frame, textvariable=type_var, values=["alcohol", "other"], width=20)
            type_combo.grid(row=0, column=1, pady=5)
            
            def update_items(*args):
                if type_var.get() == "alcohol":
                    drinks = self.db.get_all_alcoholic_drinks()
                    items = [f"{d.id} - {d.name}" for d in drinks]
                else:
                    ingredients = self.db.get_all_ingredients()
                    items = [f"{i.id} - {i.name}" for i in ingredients]
                item_combo['values'] = items
            
            type_var.trace('w', update_items)
            
            ttk.Label(ing_frame, text="Ингредиент:").grid(row=1, column=0, sticky=tk.W, pady=5)
            item_combo = ttk.Combobox(ing_frame, textvariable=item_id_var, width=20)
            item_combo.grid(row=1, column=1, pady=5)
            
            ttk.Label(ing_frame, text="Количество:").grid(row=2, column=0, sticky=tk.W, pady=5)
            ttk.Entry(ing_frame, textvariable=quantity_var, width=20).grid(row=2, column=1, pady=5)
            
            def save_ingredient():
                if item_id_var.get() and quantity_var.get() > 0:
                    ing_id = int(item_id_var.get().split(" - ")[0])
                    ingredients_list.append((type_var.get(), ing_id, quantity_var.get()))
                    ing_window.destroy()
                    update_ingredients_display()
            
            ttk.Button(ing_frame, text="Добавить", command=save_ingredient).grid(row=3, column=0, columnspan=2, pady=20)
            update_items()
        
        def update_ingredients_display():
            for widget in ing_frame.winfo_children():
                widget.destroy()
            
            for i, (ing_type, ing_id, qty) in enumerate(ingredients_list):
                if ing_type == "alcohol":
                    drink = self.db.get_alcoholic_by_id(ing_id)
                    name = drink.name if drink else "Неизвестно"
                else:
                    ing = self.db.get_ingredient_by_id(ing_id)
                    name = ing.name if ing else "Неизвестно"
                
                ttk.Label(ing_frame, text=f"{name}: {qty}").grid(row=i, column=0, sticky=tk.W, pady=2)
                ttk.Button(ing_frame, text="✖", width=3, 
                          command=lambda idx=i: remove_ingredient(idx)).grid(row=i, column=1)
        
        def remove_ingredient(idx):
            ingredients_list.pop(idx)
            update_ingredients_display()
        
        ing_frame = ttk.Frame(frame)
        ing_frame.grid(row=3, column=0, columnspan=2, pady=10, sticky=tk.W)
        
        ttk.Button(frame, text="+ Добавить ингредиент", command=add_ingredient).grid(row=4, column=0, columnspan=2, pady=10)
        
        def save():
            if not name_var.get():
                messagebox.showwarning("Ошибка", "Введите название коктейля")
                return
            
            cocktail = Cocktail(
                id=None,
                name=name_var.get(),
                price=price_var.get(),
                ingredients=ingredients_list,
                alcohol_strength=0
            )
            
            strength = self.db.calculate_cocktail_strength(cocktail)
            cocktail.alcohol_strength = strength
            
            self.db.add_cocktail(cocktail)
            self.db.update_cocktail_strength(cocktail.id, strength)
            self.refresh_cocktails()
            self.refresh_combos()
            window.destroy()
            messagebox.showinfo("Успех", f"Коктейль добавлен! Крепость: {strength:.1f}%")
        
        ttk.Button(frame, text="Сохранить коктейль", command=save).grid(row=5, column=0, columnspan=2, pady=20)
    
    def sell_cocktail(self):
        selection = self.sale_cocktail_combo.get()
        if not selection:
            messagebox.showwarning("Ошибка", "Выберите коктейль")
            return
        
        cocktail_id = int(selection.split(" - ")[0])
        
        if self.db.sell_cocktail(cocktail_id):
            self.refresh_alcohol()
            self.refresh_ingredients()
            self.refresh_combos()
            messagebox.showinfo("Успех", "Коктейль продан!")
        else:
            messagebox.showerror("Ошибка", "Недостаточно ингредиентов для приготовления")
    
    def sell_alcohol(self):
        selection = self.sale_alcohol_combo.get()
        if not selection:
            messagebox.showwarning("Ошибка", "Выберите напиток")
            return
        
        drink_id = int(selection.split(" - ")[0])
        quantity = self.sale_quantity_var.get()
        
        if quantity <= 0:
            messagebox.showwarning("Ошибка", "Введите корректное количество")
            return
        
        if self.db.sell_alcoholic_drink(drink_id, quantity):
            self.refresh_alcohol()
            self.refresh_combos()
            messagebox.showinfo("Успех", "Напиток продан!")
        else:
            messagebox.showerror("Ошибка", "Недостаточно товара на складе")
    
    def restock_alcohol(self):
        selection = self.restock_alcohol_combo.get()
        if not selection:
            messagebox.showwarning("Ошибка", "Выберите напиток")
            return
        
        drink_id = int(selection.split(" - ")[0])
        quantity = self.restock_alcohol_quantity.get()
        
        if quantity <= 0:
            messagebox.showwarning("Ошибка", "Введите корректное количество")
            return
        
        self.db.restock_alcoholic(drink_id, quantity)
        self.refresh_alcohol()
        self.refresh_combos()
        messagebox.showinfo("Успех", "Запасы пополнены!")
    
    def restock_ingredient(self):
        selection = self.restock_ingredient_combo.get()
        if not selection:
            messagebox.showwarning("Ошибка", "Выберите ингредиент")
            return
        
        ing_id = int(selection.split(" - ")[0])
        quantity = self.restock_ingredient_quantity.get()
        
        if quantity <= 0:
            messagebox.showwarning("Ошибка", "Введите корректное количество")
            return
        
        self.db.restock_ingredient(ing_id, quantity)
        self.refresh_ingredients()
        self.refresh_combos()
        messagebox.showinfo("Успех", "Запасы пополнены!")

def main():
    root = tk.Tk()
    app = DrinkApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()