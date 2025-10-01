import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from yandex_cloud_ml_sdk import YCloudML
from yandex_cloud_ml_sdk.auth import IAMTokenAuth
import pyperclip
import time
from openai import OpenAI
from gigachat import GigaChat
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Настройки аутентификации
sdk = YCloudML(
    folder_id="",  # Заменить на folder_id
    auth=IAMTokenAuth("")  # Заменить на IAM токен
)
model = sdk.models.completions("yandexgpt").configure(temperature=0.7)

deepseek_client = OpenAI(
    api_key="", # Замените на токен Deepseek
    base_url="https://api.deepseek.com"
)


giga = GigaChat(credentials="") # Заменить на токен GigaChat

# Генерация задания через YaGPT
def generate_task_from_yagpt(prompt):
    try:
        result = model.run(prompt)
        return result.alternatives[0].text
    except Exception as e:
        return f"Ошибка при генерации: {e}"

# Генерация задания через DeepSeek
def generate_task_from_deepseek(prompt):
    try:
        response = deepseek_client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "Ты преподаватель программирования. Генерируй чёткие учебные задачи."},
                {"role": "user", "content": prompt}
            ],
            stream=False
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Ошибка при генерации (DeepSeek): {e}"

def generate_task_from_gigachat(prompt):
    try:
        full_prompt = (
            "Ты преподаватель программирования. Сформулируй учебную задачу.\n\n"
            f"Запрос: {prompt}"
        )

        session = requests.Session()
        retry = Retry(total=3, backoff_factor=0.1)
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('https://', adapter)

        requests.packages.urllib3.disable_warnings()

        # Запрос с указанием кодировки UTF-8
        headers = {
            'Authorization': 'Bearer *', # Замените на Bearer токен
            "Content-Type": "application/json; charset=utf-8"
        }

        payload = {
            "model": "GigaChat",
            "messages": [{
                "role": "user",
                "content": full_prompt
            }],
            "temperature": 0.7
        }

        response = session.post(
            "https://gigachat.devices.sberbank.ru/api/v1/chat/completions",
            headers=headers,
            json=payload,  # Используем json= вместо data= для автоматической обработки кодировки
            verify=False
        )

        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return f"Ошибка API: {response.status_code} - {response.text}"

    except Exception as e:
        return f"Ошибка при генерации (GigaChat): {str(e)}"


def print_with_delay(text, widget, delay=0.01):
    widget.delete(1.0, tk.END)
    for char in text:
        widget.insert(tk.END, char)
        widget.update()
        time.sleep(delay)

# Готовые шаблоны промптов
PROMPT_TEMPLATES = [
    # Пропуски | Python | Условные конструкции
    ("Пропуски | Python | Условные конструкции",
     "Сгенерируй задание по Python на тему \"Условные конструкции (if)\". Тип задачи — пропуски. "
     "Удалите 1-2 ключевые строки и замените их на комментарии-подсказки. Код должен быть простым, до 10 строк."
     "\n\n---------------------\n\n"),

    # Ошибки | Python | Условные конструкции
    ("Ошибки | Python | Условные конструкции",
     "Сгенерируй задание по Python на тему \"Условные конструкции (if)\". Тип задачи — ошибки. "
     "Добавьте синтаксическую и логическую ошибку. Вставьте комментарии, помогающие пользователю разобраться."
     "\n\n---------------------\n\n"),

    # Пропуски | Python | Циклы
    ("Пропуски | Python | Циклы",
     "Сгенерируй задание по Python на тему \"Циклы (for, while)\". Тип задачи — пропуски. "
     "Удалите 1-2 строки, включая ключевые условия, и замените их на комментарии-подсказки."
     "\n\n---------------------\n\n"),

    # Заполнение пропусков | Python | Циклы
    ("Заполнение пропусков | Python | Циклы",
     "Сгенерируй задание по Python на тему \"Циклы (for, while)\". Тип задачи — заполнение пропусков. "
     "Задача должна включать пропуски в части кода, которые нужно заполнить. Убедитесь, что пропуски логично и понятно ведут к решению задачи."
     "\n\n---------------------\n\n"),

    # Вопрос с вариантами ответов | Python | Списки
    ("Вопрос с вариантами ответов | Python | Списки",
     "Сгенерируй задание по Python на тему \"Списки\". Тип задачи — вопрос с вариантами ответа. "
     "Задача должна содержать вопрос и 3-4 возможных ответа. Один из них должен быть правильным."
     "\n\n---------------------\n\n"),

    # Анализ кода | Python | Списки
    ("Анализ кода | Python | Списки",
     "Сгенерируй задание по Python на тему \"Списки\". Тип задачи — анализ кода. "
     "Предоставьте кусок кода с ошибками или неэффективными решениями и попросите пользователя найти ошибки и предложить улучшения."
     "\n\n---------------------\n\n"),

    # Ошибки | Python | Функции
    ("Ошибки | Python | Функции",
     "Сгенерируй задание по Python на тему \"Функции\". Тип задачи — ошибки. "
     "Добавьте логическую или синтаксическую ошибку в функцию и предложите пользователю исправить её."
     "\n\n---------------------\n\n"),

    # Пропуски | Python | Функции
    ("Пропуски | Python | Функции",
     "Сгенерируй задание по Python на тему \"Функции\". Тип задачи — пропуски. "
     "Удалите часть кода, связанную с аргументами или возвращаемыми значениями, и попросите пользователя заполнить пропуски."
     "\n\n---------------------\n\n"),

    # Вопрос с выбором | Python | ООП
    ("Вопрос с выбором | Python | ООП",
     "Сгенерируй задание по Python на тему \"Объектно-Ориентированное Программирование (ООП)\". Тип задачи — вопрос с выбором. "
     "Предоставьте вопрос и несколько вариантов ответов на тему классов и объектов в Python."
     "\n\n---------------------\n\n"),

    # Заполнение пропусков | Python | ООП
    ("Заполнение пропусков | Python | ООП",
     "Сгенерируй задание по Python на тему \"Объектно-Ориентированное Программирование (ООП)\". Тип задачи — заполнение пропусков. "
     "Вставьте пропуски в код классов и объектов, которые необходимо дополнить."
     "\n\n---------------------\n\n"),

    # Общая задача на Python
    ("Общая задача | Python",
     "Сгенерируй задачу по Python. Тип задачи — общая. Создайте задачу, которая охватывает несколько аспектов языка: переменные, условные операторы, циклы, функции."
     "\n\n---------------------\n\n")
]



# GUI приложение
class CodeGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Генератор заданий CodeTrainer AI")
        self.root.geometry("800x600")

        self.create_widgets()

    def create_widgets(self):

        prompt_label = ttk.Label(self.root, text="Выберите тип задания:")
        prompt_label.pack(pady=5)

        self.template_var = tk.StringVar()
        self.template_combobox = ttk.Combobox(self.root, textvariable=self.template_var, state="readonly", width=80)
        self.template_combobox['values'] = [name for name, _ in PROMPT_TEMPLATES]
        self.template_combobox.pack(pady=10)
        self.template_combobox.current(0)

        self.model_var = tk.StringVar(value="YandexGPT")
        model_frame = tk.LabelFrame(self.root, text="Модель ИИ")
        model_frame.pack(padx=10, anchor='nw')
        tk.Radiobutton(model_frame, text="YandexGPT", variable=self.model_var, value="YandexGPT").pack(anchor='w')
        tk.Radiobutton(model_frame, text="GigaChat", variable=self.model_var, value="GigaChat").pack(anchor='w')
        tk.Radiobutton(model_frame, text="DeepSeek", variable=self.model_var, value="DeepSeek").pack(anchor='w')

        num_label = ttk.Label(self.root, text="Количество заданий:")
        num_label.pack(pady=5)
        self.num_entry = tk.Entry(self.root, width=10)
        self.num_entry.insert(0, "1")
        self.num_entry.pack(pady=5)

        gen_btn = ttk.Button(self.root, text="Сгенерировать задания", command=self.generate_tasks)
        gen_btn.pack(pady=10)

        copy_btn = ttk.Button(self.root, text="Скопировать результат", command=self.copy_to_clipboard)
        copy_btn.pack(pady=5)

        self.check_btn = tk.Button(self.root, text="Проверить решение", command=self.open_check_window)
        self.check_btn.pack(pady=(0, 10))

        edit_btn = ttk.Button(self.root, text="Создать шаблон", command=self.open_template_creator)
        edit_btn.pack(pady=5)

        self.output_text = scrolledtext.ScrolledText(self.root, width=120, height=25)
        self.output_text.pack(padx=10, pady=10)

    def generate_tasks(self):
        task_count = self.num_entry.get()
        if not task_count.isdigit() or int(task_count) <= 0:
            messagebox.showwarning("Ошибка", "Пожалуйста, введите корректное количество заданий.")
            return

        task_count = int(task_count)
        prompt_name = self.template_combobox.get()
        prompt_text = next(template for name, template in PROMPT_TEMPLATES if name == prompt_name)

        generated_tasks = []
        for i in range(task_count):
            if self.model_var.get() == "YandexGPT":
                base_code = generate_task_from_yagpt(prompt_text)
            elif self.model_var.get() == "GigaChat":
                base_code = generate_task_from_gigachat(prompt_text)
            elif self.model_var.get() == "DeepSeek":
                base_code = generate_task_from_deepseek(prompt_text)
            else:
                base_code = "Ошибка: модель не выбрана."

            generated_tasks.append(base_code)

        self.output_text.delete('1.0', tk.END)
        print_with_delay("\n\n".join(generated_tasks), self.output_text)

    def copy_to_clipboard(self):
        result = self.output_text.get('1.0', tk.END).strip()
        if result:
            pyperclip.copy(result)
            messagebox.showinfo("Успех", "Результат скопирован в буфер обмена.")
        else:
            messagebox.showwarning("Ошибка", "Нет данных для копирования.")

    def open_template_creator(self):
        creator_window = tk.Toplevel(self.root)
        creator_window.title("Создание нового шаблона")
        creator_window.geometry("600x400")

        new_name_label = ttk.Label(creator_window, text="Введите имя нового шаблона:")
        new_name_label.pack(pady=10)

        self.new_name_entry = tk.Entry(creator_window, width=70)
        self.new_name_entry.pack(pady=10)

        prompt_label = ttk.Label(creator_window, text="Введите текст нового шаблона:")
        prompt_label.pack(pady=10)

        self.template_input = tk.Text(creator_window, height=10, width=70)
        self.template_input.pack(pady=10)

        save_btn = ttk.Button(creator_window, text="Сохранить шаблон", command=self.save_new_template)
        save_btn.pack(pady=10)

    def save_new_template(self):
        new_template_name = self.new_name_entry.get().strip()
        new_template_text = self.template_input.get("1.0", tk.END).strip()

        if not new_template_name or not new_template_text:
            messagebox.showwarning("Ошибка", "Имя шаблона и сам шаблон не могут быть пустыми.")
            return

        PROMPT_TEMPLATES.append((new_template_name, new_template_text))

        self.template_combobox['values'] = [name for name, _ in PROMPT_TEMPLATES]
        self.template_combobox.current(len(PROMPT_TEMPLATES) - 1)

        messagebox.showinfo("Успех", "Новый шаблон успешно создан.")

    def open_check_window(self):
            check_window = tk.Toplevel(self.root)
            check_window.title("Проверка решения")
            check_window.geometry("700x600")

            tk.Label(check_window, text="Задание:").pack(anchor='w', padx=10, pady=(10, 0))
            task_entry = tk.Text(check_window, height=6, font=("Courier New", 12))
            task_entry.pack(fill=tk.BOTH, expand=False, padx=10, pady=(0, 10))

            tk.Label(check_window, text="Ваш ответ:").pack(anchor='w', padx=10, pady=(0, 0))
            answer_entry = tk.Text(check_window, height=8, font=("Courier New", 12))
            answer_entry.pack(fill=tk.BOTH, expand=False, padx=10, pady=(0, 10))

            feedback_text = tk.Text(check_window, height=10, font=("Courier New", 11), bg="#f0f0f0", fg="black")
            feedback_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

            def perform_check():

                task = task_entry.get("1.0", tk.END).strip()
                answer = answer_entry.get("1.0", tk.END).strip()
                if not task or not answer:
                    messagebox.showwarning("Ошибка", "Пожалуйста, заполните и задание, и ответ.")
                    return

                prompt = (
                    f"Ты преподаватель Python. Вот задание:\n{task}\n\n"
                    f"Студент предложил такое решение:\n{answer}\n\n"
                    f"Проверь это решение. Ответь 'Верно' или 'Неверно' и объясни, если есть ошибки."
                )

                if self.model_var.get() == "YandexGPT":
                    feedback = generate_task_from_yagpt(prompt)
                elif self.model_var.get() == "GigaChat":
                    feedback = generate_task_from_gigachat(prompt)
                elif self.model_var.get() == "DeepSeek":
                    feedback = generate_task_from_deepseek(prompt)
                else:
                    feedback = "Модель не выбрана"

                feedback_text.delete("1.0", tk.END)
                feedback_text.insert(tk.END, feedback)

            tk.Button(check_window, text="Проверить решение", command=perform_check).pack(pady=(0, 10))


if __name__ == "__main__":
    root = tk.Tk()
    app = CodeGeneratorApp(root)
    root.mainloop()

