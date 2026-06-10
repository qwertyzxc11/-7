# app.py - Система управления автоперевозками с авторизацией и ролями
# Версия 2.1 - ИСПРАВЛЕННАЯ

import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import bcrypt
import random

# =====================================================
# 1. ПОДКЛЮЧЕНИЕ К БАЗЕ ДАННЫХ
# =====================================================
def connect_db():
    """Подключение к базе данных MySQL"""
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="zxcdeniska$1000-7",
            database="variant9_work"
        )
        return connection
    except Error as e:
        messagebox.showerror("Ошибка БД", f"Не удалось подключиться: {e}")
        return None


def init_users_table():
    """Создание таблицы пользователей и добавление тестовых данных"""
    conn = connect_db()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    # Создание таблицы пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS `Пользователи` (
            `id_пользователя` INT NOT NULL AUTO_INCREMENT,
            `логин` VARCHAR(50) NOT NULL UNIQUE,
            `пароль_hash` VARCHAR(255) NOT NULL,
            `роль` ENUM('admin', 'worker') DEFAULT 'worker',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (`id_пользователя`)
        ) ENGINE = InnoDB
    """)
    
    # Проверяем, есть ли пользователи
    cursor.execute("SELECT COUNT(*) FROM `Пользователи`")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Создаём тестовых пользователей
        users = [
            ('admin', 'admin123', 'admin'),
            ('worker', 'worker123', 'worker'),
        ]
        
        for login, password, role in users:
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            cursor.execute(
                "INSERT INTO `Пользователи` (`логин`, `пароль_hash`, `роль`) VALUES (%s, %s, %s)",
                (login, hashed.decode('utf-8'), role)
            )
        
        conn.commit()
    
    cursor.close()
    conn.close()


# =====================================================
# 2. КЛАСС ОКНА АВТОРИЗАЦИИ
# =====================================================
class LoginWindow:
    def __init__(self, root, on_login_success):
        self.root = root
        self.on_login_success = on_login_success
        self.captcha_result = 0
        
        self.root.title("Авторизация - Система автоперевозок")
        self.root.geometry("400x500")
        self.root.resizable(False, False)
        self.root.configure(bg="#2c3e50")
        
        self.center_window()
        self.create_widgets()
        self.generate_captcha()
    
    def center_window(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.root.winfo_screenheight() // 2) - (500 // 2)
        self.root.geometry(f"400x500+{x}+{y}")
    
    def create_widgets(self):
        # Заголовок
        title_frame = tk.Frame(self.root, bg="#2c3e50")
        title_frame.pack(pady=30)
        
        tk.Label(title_frame, text="🚛 АВТОПЕРЕВОЗКИ", 
                font=("Arial", 18, "bold"), fg="#ecf0f1", bg="#2c3e50").pack()
        tk.Label(title_frame, text="Вход в систему", 
                font=("Arial", 12), fg="#bdc3c7", bg="#2c3e50").pack()
        
        # Форма входа
        form_frame = tk.Frame(self.root, bg="#34495e", relief=tk.RIDGE, bd=2)
        form_frame.pack(pady=20, padx=30, fill=tk.BOTH, expand=True)
        
        # Логин
        tk.Label(form_frame, text="Логин:", font=("Arial", 11, "bold"),
                fg="#ecf0f1", bg="#34495e").pack(anchor=tk.W, padx=20, pady=(20,5))
        self.login_entry = tk.Entry(form_frame, font=("Arial", 11), width=30)
        self.login_entry.pack(padx=20, pady=(0,15))
        self.login_entry.focus()
        
        # Пароль
        tk.Label(form_frame, text="Пароль:", font=("Arial", 11, "bold"),
                fg="#ecf0f1", bg="#34495e").pack(anchor=tk.W, padx=20, pady=(0,5))
        self.password_entry = tk.Entry(form_frame, font=("Arial", 11), width=30, show="•")
        self.password_entry.pack(padx=20, pady=(0,15))
        
        # Капча
        tk.Label(form_frame, text="Капча:", font=("Arial", 11, "bold"),
                fg="#ecf0f1", bg="#34495e").pack(anchor=tk.W, padx=20, pady=(0,5))
        
        captcha_frame = tk.Frame(form_frame, bg="#34495e")
        captcha_frame.pack(padx=20, pady=(0,15), fill=tk.X)
        
        self.captcha_label = tk.Label(captcha_frame, text="", font=("Arial", 14, "bold"),
                                      fg="#e74c3c", bg="#34495e", width=15, relief=tk.SUNKEN)
        self.captcha_label.pack(side=tk.LEFT, padx=(0,10))
        
        tk.Button(captcha_frame, text="⟳", command=self.generate_captcha,
                 font=("Arial", 12), bg="#3498db", fg="white", width=3).pack(side=tk.LEFT)
        
        self.captcha_entry = tk.Entry(form_frame, font=("Arial", 11), width=30)
        self.captcha_entry.pack(padx=20, pady=(0,20))
        
        # Кнопка входа
        login_btn = tk.Button(form_frame, text="ВОЙТИ", command=self.check_login,
                              bg="#2ecc71", fg="white", font=("Arial", 12, "bold"),
                              padx=20, pady=10, cursor="hand2")
        login_btn.pack(pady=(0,20))
        
        # Привязка Enter
        self.password_entry.bind("<Return>", lambda e: self.check_login())
        self.captcha_entry.bind("<Return>", lambda e: self.check_login())
        
        # Информация
        info_frame = tk.Frame(self.root, bg="#2c3e50")
        info_frame.pack(pady=10)
        
        info_text = "Тестовые пользователи:\nadmin / admin123  (администратор)\nworker / worker123 (работник)"
        tk.Label(info_frame, text=info_text, font=("Arial", 8),
                fg="#7f8c8d", bg="#2c3e50", justify=tk.LEFT).pack()
    
    def generate_captcha(self):
        self.num1 = random.randint(1, 20)
        self.num2 = random.randint(1, 20)
        self.captcha_result = self.num1 + self.num2
        self.captcha_label.config(text=f"{self.num1} + {self.num2} = ?")
        self.captcha_entry.delete(0, tk.END)
    
    def check_login(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get()
        captcha_answer = self.captcha_entry.get().strip()
        
        # Проверка капчи
        if not captcha_answer.isdigit() or int(captcha_answer) != self.captcha_result:
            messagebox.showerror("Ошибка", "Неверно введена капча!")
            self.generate_captcha()
            return
        
        # Проверка в БД
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM `Пользователи` WHERE `логин` = %s", (login,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not user:
            messagebox.showerror("Ошибка", "Неверный логин или пароль!")
            self.password_entry.delete(0, tk.END)
            return
        
        # Проверка пароля
        if bcrypt.checkpw(password.encode('utf-8'), user['пароль_hash'].encode('utf-8')):
            self.root.destroy()
            self.on_login_success(user['id_пользователя'], user['логин'], user['роль'])
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль!")
            self.password_entry.delete(0, tk.END)


# =====================================================
# 3. КЛАСС ГЛАВНОГО ПРИЛОЖЕНИЯ
# =====================================================
class UniversalDatabaseApp:
    def __init__(self, root, user_id, username, role):
        self.root = root
        self.user_id = user_id
        self.username = username
        self.role = role
        
        self.root.title(f"Система автоперевозок - {username} ({'Админ' if role == 'admin' else 'Работник'})")
        self.root.geometry("1200x700")
        
        self.current_table = None
        self.current_config = None
        self.columns = []
        self.entries = {}
        self.tree = None
        
        # Разрешенные таблицы
        self.allowed_tables_for_worker = ["Водители", "Рейсы", "Грузы", "Заказы_на_перевозку"]
        
        # Создаём интерфейс
        self.create_menu_bar()
        self.create_main_frame()
        
        # Загружаем таблицу Водители
        self.switch_table("Водители")
    
    def create_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Меню Файл
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Экспорт в CSV", command=self.export_to_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.logout)
        
        # Меню Таблицы
        tables_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Таблицы", menu=tables_menu)
        
        table_list = list(TABLE_CONFIGS.keys())
        for table_name in table_list:
            if self.role == "admin" or table_name in self.allowed_tables_for_worker:
                tables_menu.add_command(
                    label=TABLE_CONFIGS[table_name]["display_name"],
                    command=lambda t=table_name: self.switch_table(t)
                )
        
        # Меню Профиль
        profile_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Профиль", menu=profile_menu)
        profile_menu.add_command(label="Сменить пароль", command=self.change_password)
        
        if self.role == "admin":
            profile_menu.add_separator()
            profile_menu.add_command(label="Управление пользователями", command=self.manage_users)
        
        # Меню Помощь
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Помощь", menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)
    
    def logout(self):
        if messagebox.askyesno("Выход", "Вы уверены, что хотите выйти?"):
            self.root.destroy()
            new_root = tk.Tk()
            LoginWindow(new_root, self.start_main_app)
            new_root.mainloop()
    
    def start_main_app(self, user_id, username, role):
        new_root = tk.Tk()
        UniversalDatabaseApp(new_root, user_id, username, role)
        new_root.mainloop()
    
    def create_main_frame(self):
        # Верхняя панель
        top_frame = tk.Frame(self.root, bg="#2c3e50", padx=10, pady=10)
        top_frame.pack(fill=tk.X)
        
        role_text = "👑 АДМИНИСТРАТОР" if self.role == "admin" else "👤 РАБОТНИК"
        role_color = "#e74c3c" if self.role == "admin" else "#2ecc71"
        
        tk.Label(top_frame, text="🚚 АВТОПЕРЕВОЗКИ - CRM", 
                font=("Arial", 14, "bold"), fg="white", bg="#2c3e50").pack(side=tk.LEFT, padx=10)
        
        tk.Label(top_frame, text=role_text, font=("Arial", 10, "bold"), 
                fg=role_color, bg="#2c3e50").pack(side=tk.LEFT, padx=10)
        
        # Выбор таблицы
        tk.Label(top_frame, text="Таблица:", font=("Arial", 11), 
                fg="white", bg="#2c3e50").pack(side=tk.LEFT, padx=(20,5))
        
        table_list = list(TABLE_CONFIGS.keys())
        self.table_combobox = ttk.Combobox(top_frame, values=table_list, 
                                           state="readonly", width=25)
        self.table_combobox.pack(side=tk.LEFT, padx=5)
        self.table_combobox.bind("<<ComboboxSelected>>", self.on_table_selected)
        
        tk.Button(top_frame, text="🔄 Обновить", command=self.refresh_table,
                 bg="#3498db", fg="white", padx=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(top_frame, text="🚪 Выход", command=self.logout,
                 bg="#e74c3c", fg="white", padx=10).pack(side=tk.RIGHT, padx=5)
        
        self.status_label = tk.Label(top_frame, text=f"Пользователь: {self.username}", 
                                     font=("Arial", 9), fg="#ecf0f1", bg="#2c3e50")
        self.status_label.pack(side=tk.RIGHT, padx=10)
        
        # Панель поиска
        search_frame = tk.Frame(self.root)
        search_frame.pack(pady=5, fill=tk.X, padx=10)
        
        tk.Label(search_frame, text="🔍 Поиск:").pack(side=tk.LEFT)
        self.search_entry = tk.Entry(search_frame, width=40)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(search_frame, text="Найти", command=self.search, bg="#3498db", fg="white").pack(side=tk.LEFT, padx=2)
        tk.Button(search_frame, text="Сброс", command=self.refresh_table, bg="#95a5a6", fg="white").pack(side=tk.LEFT, padx=2)
        
        # Кнопки действий
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)
        
        if self.role == "admin":
            tk.Button(button_frame, text="➕ Добавить", command=self.add_record,
                     bg="#2ecc71", fg="white", width=12).pack(side=tk.LEFT, padx=2)
            tk.Button(button_frame, text="🗑️ Удалить", command=self.delete_record,
                     bg="#e74c3c", fg="white", width=12).pack(side=tk.LEFT, padx=2)
        
        tk.Button(button_frame, text="✏️ Редактировать", command=self.update_record,
                 bg="#f39c12", fg="white", width=12).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="🧹 Очистить", command=self.clear_entries,
                 bg="#95a5a6", fg="white", width=12).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="📎 Экспорт CSV", command=self.export_to_csv,
                 bg="#3498db", fg="white", width=12).pack(side=tk.LEFT, padx=2)
        
        # Таблица
        tree_frame = tk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.tree = ttk.Treeview(tree_frame, show="headings", 
                                 yscrollcommand=scroll_y.set,
                                 xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
    
    def on_table_selected(self, event):
        self.switch_table(self.table_combobox.get())
    
    def switch_table(self, table_name):
        if self.role != "admin" and table_name not in self.allowed_tables_for_worker:
            messagebox.showwarning("Доступ запрещён", f"У вас нет доступа к таблице '{table_name}'")
            return
        
        self.current_table = table_name
        self.current_config = TABLE_CONFIGS.get(table_name)
        
        if not self.current_config:
            return
        
        self.columns = self.current_config["columns"]
        self.root.title(f"Автоперевозки - {self.current_config['display_name']}")
        self.refresh_table()
    
    def refresh_table(self):
        if not self.current_table:
            return
        
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        columns_names = [col['name'] for col in self.columns]
        
        query = f"SELECT {', '.join(columns_names)} FROM `{self.current_table}`"
        
        try:
            cursor.execute(query)
            rows = cursor.fetchall()
            
            self.tree["columns"] = columns_names
            for col in self.columns:
                self.tree.heading(col['name'], text=col['label'])
                width = 80 if col.get('pk') else 150
                self.tree.column(col['name'], width=width)
            
            for row in rows:
                formatted_row = []
                for value in row:
                    if hasattr(value, 'total_seconds'):
                        formatted_row.append(str(value))
                    else:
                        formatted_row.append(value)
                self.tree.insert("", tk.END, values=formatted_row)
            
            self.status_label.config(text=f"{self.username} | {self.current_table} | Записей: {len(rows)}")
            
        except Error as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные: {e}")
        finally:
            cursor.close()
            conn.close()
    
    def on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        
        values = self.tree.item(selected[0])['values']
        
        for i, col in enumerate(self.columns):
            col_name = col['name']
            if col_name in self.entries:
                self.entries[col_name].delete(0, tk.END)
                self.entries[col_name].insert(0, str(values[i]) if values[i] is not None else "")
    
    def get_pk_name(self):
        for col in self.columns:
            if col.get('pk'):
                return col['name']
        return None
    
    def get_pk_value_from_selected(self):
        selected = self.tree.selection()
        if not selected:
            return None
        
        values = self.tree.item(selected[0])['values']
        pk_name = self.get_pk_name()
        if not pk_name:
            return None
        
        pk_index = [col['name'] for col in self.columns].index(pk_name)
        return values[pk_index]
    
    def add_record(self):
        if self.role != "admin":
            messagebox.showwarning("Доступ запрещён", "Только администратор может добавлять записи")
            return
        
        # Создаём окно добавления
        AddRecordWindow(self.root, self.current_table, self.columns, self.refresh_table)
    
    def update_record(self):
        pk_value = self.get_pk_value_from_selected()
        if not pk_value:
            messagebox.showwarning("Предупреждение", "Выберите запись для обновления")
            return
        
        # Создаём окно редактирования
        EditRecordWindow(self.root, self.current_table, self.columns, pk_value, self.refresh_table)
    
    def delete_record(self):
        if self.role != "admin":
            messagebox.showwarning("Доступ запрещён", "Только администратор может удалять записи")
            return
        
        pk_value = self.get_pk_value_from_selected()
        if not pk_value:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления")
            return
        
        if not messagebox.askyesno("Подтверждение", "Удалить запись?"):
            return
        
        pk_name = self.get_pk_name()
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        query = f"DELETE FROM `{self.current_table}` WHERE `{pk_name}` = %s"
        
        try:
            cursor.execute(query, (pk_value,))
            conn.commit()
            messagebox.showinfo("Успех", "Запись удалена")
            self.refresh_table()
        except Error as e:
            messagebox.showerror("Ошибка БД", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def clear_entries(self):
        pass
    
    def search(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            self.refresh_table()
            return
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        
        text_columns = [col['name'] for col in self.columns if not col.get('pk')]
        
        if not text_columns:
            self.refresh_table()
            return
        
        conditions = " OR ".join([f"`{col}` LIKE %s" for col in text_columns])
        query = f"SELECT * FROM `{self.current_table}` WHERE {conditions}"
        
        try:
            cursor.execute(query, tuple([f"%{keyword}%"] * len(text_columns)))
            rows = cursor.fetchall()
            
            for row in self.tree.get_children():
                self.tree.delete(row)
            
            for row in rows:
                formatted_row = []
                for value in row:
                    if hasattr(value, 'total_seconds'):
                        formatted_row.append(str(value))
                    else:
                        formatted_row.append(value)
                self.tree.insert("", tk.END, values=formatted_row)
            
            self.status_label.config(text=f"Поиск: найдено {len(rows)} записей")
            
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def export_to_csv(self):
        import csv
        
        if not self.current_table:
            return
        
        filename = f"{self.current_table}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        columns_names = [col['name'] for col in self.columns]
        query = f"SELECT * FROM `{self.current_table}`"
        
        try:
            cursor.execute(query)
            rows = cursor.fetchall()
            
            with open(filename, 'w', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerow([col['label'] for col in self.columns])
                writer.writerows(rows)
            
            messagebox.showinfo("Успех", f"Экспортировано в {filename}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()
    
    def manage_users(self):
        UserManagementWindow(self.root, self.refresh_table)
    
    def change_password(self):
        ChangePasswordWindow(self.root, self.user_id, self.username)
    
    def show_about(self):
        role_text = "Администратор (полный доступ)" if self.role == "admin" else "Работник"
        about_text = f"""Система управления автоперевозками
Версия 2.1
Пользователь: {self.username}
Роль: {role_text}

Функции:
- Просмотр всех таблиц
- Редактирование данных
- Экспорт в CSV
- {'Управление пользователями' if self.role == 'admin' else 'Смена пароля'}
- Защита входа: капча + хеширование

© 2024"""
        messagebox.showinfo("О программе", about_text)


# =====================================================
# 4. ОКНО ДОБАВЛЕНИЯ ЗАПИСИ
# =====================================================
class AddRecordWindow:
    def __init__(self, parent, table_name, columns, refresh_callback):
        self.parent = parent
        self.table_name = table_name
        self.columns = columns
        self.refresh_callback = refresh_callback
        self.entries = {}
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"Добавить запись - {table_name}")
        self.window.geometry("500x400")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        frame = tk.Frame(self.window, padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        for col in self.columns:
            if col.get('pk') and col.get('auto_increment'):
                continue
            
            tk.Label(frame, text=f"{col['label']}:", font=("Arial", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
            entry = tk.Entry(frame, width=40)
            entry.grid(row=row, column=1, padx=10, pady=5)
            
            if col['name'] == 'дата':
                entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
            elif col['name'] == 'время_отправления':
                entry.insert(0, "12:00:00")
            
            self.entries[col['name']] = entry
            row += 1
        
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="Сохранить", command=self.save,
                 bg="#2ecc71", fg="white", padx=20).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Отмена", command=self.window.destroy,
                 bg="#95a5a6", fg="white", padx=20).pack(side=tk.LEFT)
    
    def save(self):
        values = {}
        for col_name, entry in self.entries.items():
            value = entry.get().strip()
            if value == "":
                value = None
            values[col_name] = value
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        columns_names = list(values.keys())
        placeholders = ", ".join(["%s"] * len(columns_names))
        query = f"INSERT INTO `{self.table_name}` ({', '.join(columns_names)}) VALUES ({placeholders})"
        
        try:
            cursor.execute(query, list(values.values()))
            conn.commit()
            messagebox.showinfo("Успех", "Запись добавлена")
            self.window.destroy()
            self.refresh_callback()
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()


# =====================================================
# 5. ОКНО РЕДАКТИРОВАНИЯ ЗАПИСИ
# =====================================================
class EditRecordWindow:
    def __init__(self, parent, table_name, columns, pk_value, refresh_callback):
        self.parent = parent
        self.table_name = table_name
        self.columns = columns
        self.pk_value = pk_value
        self.refresh_callback = refresh_callback
        self.entries = {}
        
        # Находим имя PK
        self.pk_name = None
        for col in columns:
            if col.get('pk'):
                self.pk_name = col['name']
                break
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"Редактировать запись - {table_name}")
        self.window.geometry("500x400")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.load_data()
        self.create_widgets()
    
    def load_data(self):
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        query = f"SELECT * FROM `{self.table_name}` WHERE `{self.pk_name}` = %s"
        
        try:
            cursor.execute(query, (self.pk_value,))
            self.row_data = cursor.fetchone()
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
            self.row_data = None
        finally:
            cursor.close()
            conn.close()
    
    def create_widgets(self):
        frame = tk.Frame(self.window, padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        row = 0
        col_index = 0
        for col in self.columns:
            if col.get('pk') and col.get('auto_increment'):
                continue
            
            tk.Label(frame, text=f"{col['label']}:", font=("Arial", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
            entry = tk.Entry(frame, width=40)
            entry.grid(row=row, column=1, padx=10, pady=5)
            
            if self.row_data and col_index < len(self.row_data):
                value = self.row_data[col_index]
                if value is not None:
                    entry.insert(0, str(value))
            
            self.entries[col['name']] = entry
            row += 1
            col_index += 1
        
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="Сохранить", command=self.save,
                 bg="#f39c12", fg="white", padx=20).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Отмена", command=self.window.destroy,
                 bg="#95a5a6", fg="white", padx=20).pack(side=tk.LEFT)
    
    def save(self):
        values = {}
        for col_name, entry in self.entries.items():
            value = entry.get().strip()
            if value == "":
                value = None
            values[col_name] = value
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        set_clause = ", ".join([f"`{col}` = %s" for col in values.keys()])
        query = f"UPDATE `{self.table_name}` SET {set_clause} WHERE `{self.pk_name}` = %s"
        
        try:
            params = list(values.values()) + [self.pk_value]
            cursor.execute(query, params)
            conn.commit()
            messagebox.showinfo("Успех", "Запись обновлена")
            self.window.destroy()
            self.refresh_callback()
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()


# =====================================================
# 6. КЛАСС УПРАВЛЕНИЯ ПОЛЬЗОВАТЕЛЯМИ
# =====================================================
class UserManagementWindow:
    def __init__(self, parent, refresh_callback):
        self.parent = parent
        self.refresh_callback = refresh_callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Управление пользователями")
        self.window.geometry("600x400")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_users()
    
    def create_widgets(self):
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="➕ Добавить", command=self.add_user,
                 bg="#2ecc71", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="🔄 Обновить", command=self.load_users,
                 bg="#3498db", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="🗑️ Удалить", command=self.delete_user,
                 bg="#e74c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        
        tree_frame = tk.Frame(self.window)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree = ttk.Treeview(tree_frame, show="headings", yscrollcommand=scroll_y.set)
        scroll_y.config(command=self.tree.yview)
        
        self.tree["columns"] = ("id", "login", "role", "created")
        self.tree.heading("id", text="ID")
        self.tree.heading("login", text="Логин")
        self.tree.heading("role", text="Роль")
        self.tree.heading("created", text="Дата создания")
        
        self.tree.column("id", width=50)
        self.tree.column("login", width=150)
        self.tree.column("role", width=100)
        self.tree.column("created", width=150)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<Double-1>", self.edit_user)
    
    def load_users(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM `Пользователи`")
        users = cursor.fetchall()
        cursor.close()
        conn.close()
        
        for user in users:
            self.tree.insert("", tk.END, values=(
                user['id_пользователя'],
                user['логин'],
                "Админ" if user['роль'] == 'admin' else "Работник",
                user['created_at'].strftime("%Y-%m-%d %H:%M") if user['created_at'] else ""
            ))
    
    def add_user(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Добавить пользователя")
        dialog.geometry("300x300")
        dialog.transient(self.window)
        dialog.grab_set()
        
        tk.Label(dialog, text="Логин:").pack(pady=(20,5))
        login_entry = tk.Entry(dialog, width=25)
        login_entry.pack()
        
        tk.Label(dialog, text="Пароль:").pack(pady=(10,5))
        password_entry = tk.Entry(dialog, width=25, show="•")
        password_entry.pack()
        
        tk.Label(dialog, text="Роль:").pack(pady=(10,5))
        role_var = tk.StringVar(value="worker")
        role_frame = tk.Frame(dialog)
        role_frame.pack()
        tk.Radiobutton(role_frame, text="Работник", variable=role_var, value="worker").pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(role_frame, text="Админ", variable=role_var, value="admin").pack(side=tk.LEFT, padx=10)
        
        def save():
            login = login_entry.get().strip()
            password = password_entry.get()
            role = role_var.get()
            
            if not login or not password:
                messagebox.showerror("Ошибка", "Заполните все поля")
                return
            
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            conn = connect_db()
            if not conn:
                return
            
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO `Пользователи` (`логин`, `пароль_hash`, `роль`) VALUES (%s, %s, %s)",
                    (login, hashed.decode('utf-8'), role)
                )
                conn.commit()
                messagebox.showinfo("Успех", "Пользователь добавлен")
                dialog.destroy()
                self.load_users()
            except Error as e:
                messagebox.showerror("Ошибка", str(e))
            finally:
                cursor.close()
                conn.close()
        
        tk.Button(dialog, text="Сохранить", command=save, bg="#2ecc71", fg="white").pack(pady=20)
    
    def edit_user(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        
        values = self.tree.item(selected[0])['values']
        user_id = values[0]
        current_login = values[1]
        
        dialog = tk.Toplevel(self.window)
        dialog.title("Редактировать пользователя")
        dialog.geometry("300x250")
        dialog.transient(self.window)
        dialog.grab_set()
        
        tk.Label(dialog, text=f"Пользователь: {current_login}", font=("Arial", 10, "bold")).pack(pady=20)
        
        tk.Label(dialog, text="Новый пароль (оставьте пустым):").pack(pady=(10,5))
        password_entry = tk.Entry(dialog, width=25, show="•")
        password_entry.pack()
        
        def update():
            password = password_entry.get()
            
            if password:
                hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
                
                conn = connect_db()
                if not conn:
                    return
                
                cursor = conn.cursor()
                try:
                    cursor.execute(
                        "UPDATE `Пользователи` SET `пароль_hash` = %s WHERE `id_пользователя` = %s",
                        (hashed.decode('utf-8'), user_id)
                    )
                    conn.commit()
                    messagebox.showinfo("Успех", "Пароль изменён")
                    dialog.destroy()
                except Error as e:
                    messagebox.showerror("Ошибка", str(e))
                finally:
                    cursor.close()
                    conn.close()
            else:
                dialog.destroy()
        
        tk.Button(dialog, text="Сохранить", command=update, bg="#f39c12", fg="white").pack(pady=20)
    
    def delete_user(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите пользователя")
            return
        
        values = self.tree.item(selected[0])['values']
        user_id = values[0]
        login = values[1]
        
        if not messagebox.askyesno("Подтверждение", f"Удалить '{login}'?"):
            return
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM `Пользователи` WHERE `id_пользователя` = %s", (user_id,))
            conn.commit()
            messagebox.showinfo("Успех", "Пользователь удалён")
            self.load_users()
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()


# =====================================================
# 7. КЛАСС СМЕНЫ ПАРОЛЯ
# =====================================================
class ChangePasswordWindow:
    def __init__(self, parent, user_id, username):
        self.parent = parent
        self.user_id = user_id
        self.username = username
        
        self.window = tk.Toplevel(parent)
        self.window.title("Смена пароля")
        self.window.geometry("350x250")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.center_window()
        self.create_widgets()
    
    def center_window(self):
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (350 // 2)
        y = (self.window.winfo_screenheight() // 2) - (250 // 2)
        self.window.geometry(f"350x250+{x}+{y}")
    
    def create_widgets(self):
        tk.Label(self.window, text=f"Смена пароля для: {self.username}", 
                font=("Arial", 12, "bold")).pack(pady=20)
        
        tk.Label(self.window, text="Новый пароль:").pack(pady=(10,5))
        self.new_password = tk.Entry(self.window, width=30, show="•")
        self.new_password.pack()
        
        tk.Label(self.window, text="Подтверждение:").pack(pady=(10,5))
        self.confirm_password = tk.Entry(self.window, width=30, show="•")
        self.confirm_password.pack()
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Сохранить", command=self.change_password,
                 bg="#2ecc71", fg="white", padx=15).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Отмена", command=self.window.destroy,
                 bg="#95a5a6", fg="white", padx=15).pack(side=tk.LEFT)
    
    def change_password(self):
        new_pass = self.new_password.get()
        confirm_pass = self.confirm_password.get()
        
        if not new_pass:
            messagebox.showerror("Ошибка", "Введите пароль")
            return
        
        if new_pass != confirm_pass:
            messagebox.showerror("Ошибка", "Пароли не совпадают")
            return
        
        hashed = bcrypt.hashpw(new_pass.encode('utf-8'), bcrypt.gensalt())
        
        conn = connect_db()
        if not conn:
            return
        
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE `Пользователи` SET `пароль_hash` = %s WHERE `id_пользователя` = %s",
                (hashed.decode('utf-8'), self.user_id)
            )
            conn.commit()
            messagebox.showinfo("Успех", "Пароль изменён")
            self.window.destroy()
        except Error as e:
            messagebox.showerror("Ошибка", str(e))
        finally:
            cursor.close()
            conn.close()


# =====================================================
# 8. КОНФИГУРАЦИЯ ТАБЛИЦ
# =====================================================
TABLE_CONFIGS = {
    "Водители": {
        "display_name": "👨‍✈️ Водители",
        "columns": [
            {"name": "id_водителя", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "фамилия", "label": "Фамилия", "required": True},
            {"name": "имя", "label": "Имя", "required": True},
            {"name": "отчество", "label": "Отчество", "required": False},
            {"name": "права", "label": "Права", "required": False},
            {"name": "стаж", "label": "Стаж (лет)", "required": False},
            {"name": "телефон", "label": "Телефон", "required": False},
        ]
    },
    "Транспорт": {
        "display_name": "🚚 Транспорт",
        "columns": [
            {"name": "id_транспорта", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "госномер", "label": "Госномер", "required": True},
            {"name": "модель", "label": "Модель", "required": True},
            {"name": "грузоподъёмность", "label": "Грузоподъёмность (т)", "required": False},
            {"name": "статус", "label": "Статус", "required": False},
        ]
    },
    "Маршруты": {
        "display_name": "🗺️ Маршруты",
        "columns": [
            {"name": "id_маршрута", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "откуда", "label": "Откуда", "required": True},
            {"name": "куда", "label": "Куда", "required": True},
            {"name": "расстояние_км", "label": "Расстояние (км)", "required": False},
            {"name": "время_в_пути", "label": "Время в пути", "required": False},
        ]
    },
    "Рейсы": {
        "display_name": "✈️ Рейсы",
        "columns": [
            {"name": "id_рейса", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "дата", "label": "Дата", "required": True},
            {"name": "время_отправления", "label": "Время отправления", "required": True},
            {"name": "id_водителя", "label": "ID Водителя", "required": False},
            {"name": "id_транспорта", "label": "ID Транспорта", "required": False},
            {"name": "id_маршрута", "label": "ID Маршрута", "required": False},
        ]
    },
    "Грузы": {
        "display_name": "📦 Грузы",
        "columns": [
            {"name": "id_груза", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "название", "label": "Название", "required": True},
            {"name": "вес_кг", "label": "Вес (кг)", "required": False},
            {"name": "получатель", "label": "Получатель", "required": False},
        ]
    },
    "Заказы_на_перевозку": {
        "display_name": "📋 Заказы на перевозку",
        "columns": [
            {"name": "id_заказа", "label": "ID", "pk": True, "auto_increment": True},
            {"name": "id_рейса", "label": "ID Рейса", "required": False},
            {"name": "id_груза", "label": "ID Груза", "required": False},
            {"name": "стоимость", "label": "Стоимость (руб)", "required": False},
        ]
    }
}


# =====================================================
# 9. ЗАПУСК ПРИЛОЖЕНИЯ
# =====================================================
def main():
    init_users_table()
    
    root = tk.Tk()
    
    def on_login_success(user_id, username, role):
        main_root = tk.Tk()
        UniversalDatabaseApp(main_root, user_id, username, role)
        main_root.mainloop()
    
    LoginWindow(root, on_login_success)
    root.mainloop()


if __name__ == "__main__":
    main()