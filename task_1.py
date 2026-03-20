import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
from tkinter import StringVar
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class Student:
    id: Optional[int]
    first_name: str
    last_name: str
    patronymic: str
    group_name: str
    grades: List[int]

class StudentDatabase:
    
    def __init__(self, db_name="students.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()
    
    def create_table(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                patronymic TEXT,
                group_name TEXT NOT NULL,
                grade1 INTEGER,
                grade2 INTEGER,
                grade3 INTEGER,
                grade4 INTEGER
            )
        ''')
        self.conn.commit()
    
    def add_student(self, student: Student):
        self.cursor.execute('''
            INSERT INTO students 
            (first_name, last_name, patronymic, group_name, grade1, grade2, grade3, grade4)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student.first_name, student.last_name, student.patronymic, 
              student.group_name, *student.grades))
        self.conn.commit()
    
    def get_all_students(self) -> List[Student]:
        self.cursor.execute('SELECT * FROM students ORDER BY last_name, first_name')
        rows = self.cursor.fetchall()
        students = []
        for row in rows:
            student = Student(
                id=row[0],
                first_name=row[1],
                last_name=row[2],
                patronymic=row[3],
                group_name=row[4],
                grades=[row[5], row[6], row[7], row[8]]
            )
            students.append(student)
        return students
    
    def get_student_by_id(self, student_id: int) -> Optional[Student]:
        self.cursor.execute('SELECT * FROM students WHERE id = ?', (student_id,))
        row = self.cursor.fetchone()
        if row:
            return Student(
                id=row[0],
                first_name=row[1],
                last_name=row[2],
                patronymic=row[3],
                group_name=row[4],
                grades=[row[5], row[6], row[7], row[8]]
            )
        return None
    
    def update_student(self, student: Student):
        self.cursor.execute('''
            UPDATE students 
            SET first_name=?, last_name=?, patronymic=?, group_name=?, 
                grade1=?, grade2=?, grade3=?, grade4=?
            WHERE id=?
        ''', (student.first_name, student.last_name, student.patronymic,
              student.group_name, *student.grades, student.id))
        self.conn.commit()
    
    def delete_student(self, student_id: int):
        self.cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
        self.conn.commit()
    
    def get_students_by_group(self, group_name: str) -> List[Student]:
        self.cursor.execute('''
            SELECT * FROM students 
            WHERE group_name = ? 
            ORDER BY last_name, first_name
        ''', (group_name,))
        rows = self.cursor.fetchall()
        students = []
        for row in rows:
            student = Student(
                id=row[0],
                first_name=row[1],
                last_name=row[2],
                patronymic=row[3],
                group_name=row[4],
                grades=[row[5], row[6], row[7], row[8]]
            )
            students.append(student)
        return students
    
    def get_group_average(self, group_name: str) -> float:
        students = self.get_students_by_group(group_name)
        if not students:
            return 0.0
        
        total_sum = 0
        total_grades = 0
        for student in students:
            total_sum += sum(student.grades)
            total_grades += len(student.grades)
        
        return total_sum / total_grades if total_grades > 0 else 0.0
    
    def get_groups(self) -> List[str]:
        self.cursor.execute('SELECT DISTINCT group_name FROM students ORDER BY group_name')
        rows = self.cursor.fetchall()
        return [row[0] for row in rows]
    
    def close(self):
        self.conn.close()

class StudentApp:
    
    def __init__(self, root):
        self.root = root
        self.root.title("Управление студентами")
        self.root.geometry("900x550")
        
        self.db = StudentDatabase()
        
        self.create_widgets()
        self.refresh_student_list()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        title_label = ttk.Label(main_frame, text="Управление студентами", 
                                font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, pady=(0, 10))
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Button(button_frame, text="1. Добавить студента", 
                  command=self.add_student_window).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="2. Просмотр всех студентов", 
                  command=self.refresh_student_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="3. Просмотр одного студента", 
                  command=self.view_student).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="4. Редактировать", 
                  command=self.edit_student_window).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="5. Удалить", 
                  command=self.delete_student).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="6. Средний балл группы", 
                  command=self.view_group_average).pack(side=tk.LEFT, padx=5)
        
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)
        
        columns = ('id', 'last_name', 'first_name', 'patronymic', 'group', 'grade1', 'grade2', 'grade3', 'grade4', 'average')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
        
        self.tree.heading('id', text='ID')
        self.tree.heading('last_name', text='Фамилия')
        self.tree.heading('first_name', text='Имя')
        self.tree.heading('patronymic', text='Отчество')
        self.tree.heading('group', text='Группа')
        self.tree.heading('grade1', text='Оценка 1')
        self.tree.heading('grade2', text='Оценка 2')
        self.tree.heading('grade3', text='Оценка 3')
        self.tree.heading('grade4', text='Оценка 4')
        self.tree.heading('average', text='Средний балл')
        
        self.tree.column('id', width=50)
        self.tree.column('last_name', width=120)
        self.tree.column('first_name', width=120)
        self.tree.column('patronymic', width=120)
        self.tree.column('group', width=100)
        self.tree.column('grade1', width=80)
        self.tree.column('grade2', width=80)
        self.tree.column('grade3', width=80)
        self.tree.column('grade4', width=80)
        self.tree.column('average', width=100)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        self.status_bar = ttk.Label(main_frame, text="Готов", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def refresh_student_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        students = self.db.get_all_students()
        
        for student in students:
            average = sum(student.grades) / len(student.grades) if student.grades else 0
            self.tree.insert('', tk.END, values=(
                student.id,
                student.last_name,
                student.first_name,
                student.patronymic,
                student.group_name,
                student.grades[0] if student.grades[0] > 0 else '-',
                student.grades[1] if student.grades[1] > 0 else '-',
                student.grades[2] if student.grades[2] > 0 else '-',
                student.grades[3] if student.grades[3] > 0 else '-',
                f"{average:.2f}"
            ))
        
        self.status_bar.config(text=f"Всего студентов: {len(students)}")
    
    def get_selected_student_id(self) -> Optional[int]:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите студента")
            return None
        
        values = self.tree.item(selected[0])['values']
        return values[0]
    
    def add_student_window(self):
        window = Toplevel(self.root)
        window.title("Добавление студента")
        window.geometry("450x450")
        window.resizable(False, False)
        window.grab_set()
        
        first_name_var = StringVar()
        last_name_var = StringVar()
        patronymic_var = StringVar()
        group_var = StringVar()
        grades_vars = [StringVar() for _ in range(4)]
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Фамилия:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=last_name_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Имя:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=first_name_var, width=30).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Отчество:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=patronymic_var, width=30).grid(row=2, column=1, pady=5)
        
        ttk.Label(frame, text="Группа:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=group_var, width=30).grid(row=3, column=1, pady=5)
        
        ttk.Label(frame, text="Оценки (2-5):", font=('Arial', 10, 'bold')).grid(row=4, column=0, columnspan=2, pady=10)
        
        for i in range(4):
            ttk.Label(frame, text=f"Оценка {i+1}:").grid(row=5+i, column=0, sticky=tk.W, pady=5)
            ttk.Entry(frame, textvariable=grades_vars[i], width=10).grid(row=5+i, column=1, sticky=tk.W, pady=5)
        
        def save_student():
            if not last_name_var.get() or not first_name_var.get() or not group_var.get():
                messagebox.showwarning("Предупреждение", "Заполните обязательные поля (Фамилия, Имя, Группа)")
                return
            
            grades = []
            for var in grades_vars:
                val = var.get()
                if val:
                    try:
                        grade = int(val)
                        if 2 <= grade <= 5:
                            grades.append(grade)
                        else:
                            messagebox.showwarning("Предупреждение", "Оценка должна быть от 2 до 5")
                            return
                    except ValueError:
                        messagebox.showwarning("Предупреждение", "Оценка должна быть числом")
                        return
                else:
                    grades.append(0)
            
            student = Student(
                id=None,
                first_name=first_name_var.get(),
                last_name=last_name_var.get(),
                patronymic=patronymic_var.get(),
                group_name=group_var.get(),
                grades=grades
            )
            
            self.db.add_student(student)
            self.refresh_student_list()
            messagebox.showinfo("Успех", "Студент добавлен!")
            window.destroy()
        
        ttk.Button(frame, text="Сохранить", command=save_student).grid(row=9, column=0, columnspan=2, pady=20)
    
    def view_student(self):
        student_id = self.get_selected_student_id()
        if not student_id:
            return
        
        student = self.db.get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Ошибка", "Студент не найден")
            return
        
        window = Toplevel(self.root)
        window.title(f"Студент: {student.last_name} {student.first_name}")
        window.geometry("400x400")
        window.resizable(False, False)
        window.grab_set()
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="ИНФОРМАЦИЯ О СТУДЕНТЕ", font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=2, pady=10)
        
        ttk.Label(frame, text="Фамилия:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, text=student.last_name).grid(row=1, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="Имя:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, text=student.first_name).grid(row=2, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="Отчество:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, text=student.patronymic or "-").grid(row=3, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="Группа:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, text=student.group_name).grid(row=4, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(frame, text="ОЦЕНКИ", font=('Arial', 10, 'bold')).grid(row=5, column=0, columnspan=2, pady=10)
        
        for i, grade in enumerate(student.grades, 1):
            ttk.Label(frame, text=f"Оценка {i}:").grid(row=5+i, column=0, sticky=tk.W, pady=5)
            ttk.Label(frame, text=str(grade) if grade > 0 else "-").grid(row=5+i, column=1, sticky=tk.W, pady=5)
        
        average = sum(student.grades) / len(student.grades) if student.grades else 0
        ttk.Label(frame, text="СРЕДНИЙ БАЛЛ:", font=('Arial', 10, 'bold')).grid(row=10, column=0, columnspan=2, pady=10)
        ttk.Label(frame, text=f"{average:.2f}", font=('Arial', 14, 'bold')).grid(row=11, column=0, columnspan=2)
        
        ttk.Button(frame, text="Закрыть", command=window.destroy).grid(row=12, column=0, columnspan=2, pady=20)
    
    def edit_student_window(self):
        student_id = self.get_selected_student_id()
        if not student_id:
            return
        
        student = self.db.get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Ошибка", "Студент не найден")
            return
        
        window = Toplevel(self.root)
        window.title(f"Редактирование")
        window.geometry("450x450")
        window.resizable(False, False)
        window.grab_set()
        
        first_name_var = StringVar(value=student.first_name)
        last_name_var = StringVar(value=student.last_name)
        patronymic_var = StringVar(value=student.patronymic or "")
        group_var = StringVar(value=student.group_name)
        grades_vars = [StringVar(value=str(g) if g > 0 else "") for g in student.grades]
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Фамилия:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=last_name_var, width=30).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Имя:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=first_name_var, width=30).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Отчество:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=patronymic_var, width=30).grid(row=2, column=1, pady=5)
        
        ttk.Label(frame, text="Группа:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=group_var, width=30).grid(row=3, column=1, pady=5)
        
        ttk.Label(frame, text="Оценки (2-5):", font=('Arial', 10, 'bold')).grid(row=4, column=0, columnspan=2, pady=10)
        
        for i in range(4):
            ttk.Label(frame, text=f"Оценка {i+1}:").grid(row=5+i, column=0, sticky=tk.W, pady=5)
            ttk.Entry(frame, textvariable=grades_vars[i], width=10).grid(row=5+i, column=1, sticky=tk.W, pady=5)
        
        def update_student():
            if not last_name_var.get() or not first_name_var.get() or not group_var.get():
                messagebox.showwarning("Предупреждение", "Заполните обязательные поля")
                return
            
            grades = []
            for var in grades_vars:
                val = var.get()
                if val:
                    try:
                        grade = int(val)
                        if 2 <= grade <= 5:
                            grades.append(grade)
                        else:
                            messagebox.showwarning("Предупреждение", "Оценка должна быть от 2 до 5")
                            return
                    except ValueError:
                        messagebox.showwarning("Предупреждение", "Оценка должна быть числом")
                        return
                else:
                    grades.append(0)
            
            updated_student = Student(
                id=student.id,
                first_name=first_name_var.get(),
                last_name=last_name_var.get(),
                patronymic=patronymic_var.get(),
                group_name=group_var.get(),
                grades=grades
            )
            
            self.db.update_student(updated_student)
            self.refresh_student_list()
            messagebox.showinfo("Успех", "Данные обновлены!")
            window.destroy()
        
        ttk.Button(frame, text="Обновить", command=update_student).grid(row=9, column=0, columnspan=2, pady=20)
    
    def delete_student(self):
        student_id = self.get_selected_student_id()
        if not student_id:
            return
        
        if messagebox.askyesno("Подтверждение", "Удалить студента?"):
            self.db.delete_student(student_id)
            self.refresh_student_list()
            messagebox.showinfo("Успех", "Студент удален")
    
    def view_group_average(self):
        groups = self.db.get_groups()
        if not groups:
            messagebox.showinfo("Информация", "Нет студентов в базе")
            return
        
        window = Toplevel(self.root)
        window.title("Средний балл группы")
        window.geometry("400x300")
        window.resizable(False, False)
        window.grab_set()
        
        frame = ttk.Frame(window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Выберите группу:", font=('Arial', 11)).pack(pady=10)
        
        group_var = StringVar()
        group_combo = ttk.Combobox(frame, textvariable=group_var, values=groups, width=30)
        group_combo.pack(pady=10)
        
        def show_average():
            group = group_var.get()
            if not group:
                messagebox.showwarning("Предупреждение", "Выберите группу")
                return
            
            avg = self.db.get_group_average(group)
            students = self.db.get_students_by_group(group)
            
            result_text = f"Группа: {group}\n"
            result_text += f"Количество студентов: {len(students)}\n"
            result_text += f"Средний балл группы: {avg:.2f}\n\n"
            result_text += "Студенты группы:\n"
            result_text += "-" * 40 + "\n"
            
            for student in students:
                student_avg = sum(student.grades) / len(student.grades)
                result_text += f"{student.last_name} {student.first_name}: {student_avg:.2f}\n"
            
            messagebox.showinfo("Результат", result_text)
        
        ttk.Button(frame, text="Показать", command=show_average).pack(pady=20)
        ttk.Button(frame, text="Закрыть", command=window.destroy).pack()
    
    def __del__(self):
        if hasattr(self, 'db'):
            self.db.close()

def main():
    root = tk.Tk()
    app = StudentApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()